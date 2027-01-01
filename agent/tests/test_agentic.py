"""Tests for agentic mode. Run from the agent folder:  python -m unittest discover tests"""
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import agentic  # noqa: E402
from llm import MockModel  # noqa: E402
from tools import load_reviews, search_reviews  # noqa: E402

SAMPLE = HERE / "sample_reviews.csv"


def make_args(tmp, *extra):
    return agentic.parse_args(["--data", str(SAMPLE), "--company", "FreshBite", "--auto-approve",
                               "--runs-dir", tmp, *extra])


class FakeOpenAI(BaseHTTPRequestHandler):
    """A local stand-in for an OpenAI-compatible API (like Groq), driven by the mock agent."""

    seen_auth = []
    seen_agents = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        FakeOpenAI.seen_auth.append(self.headers.get("Authorization"))
        FakeOpenAI.seen_agents.append(self.headers.get("User-Agent"))
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "tools" in payload:
            turn = agentic.MockAgent().chat(payload["messages"], payload["tools"])
            message = {"role": "assistant", "content": turn["content"] or None, "tool_calls": [
                {"id": c["id"] + f"_{len(payload['messages'])}", "type": "function",
                 "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}} for c in turn["tool_calls"]]}
        else:  # the labelling sub-agent: answer from the prompt text, as a model would
            prompt = payload["messages"][-1]["content"]
            ids = re.findall(r"^- ([a-z_]+):", prompt, flags=re.M)
            codebook = {"themes": [{"id": i} for i in ids]}
            reviews = [{"id": rid, "text": text, "rating": None}
                       for rid, text in re.findall(r'<review id="([^"]+)">(.*?)</review>', prompt, flags=re.S)]
            labels = [MockModel()._label(r, codebook) for r in reviews]
            message = {"role": "assistant", "content": "```json\n" + json.dumps({"labels": labels}) + "\n```"}
        body = json.dumps({"choices": [{"message": message}], "usage": {"total_tokens": 100}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        args = make_args(self.tmp.name)
        reviews, quality = load_reviews(SAMPLE)
        log = agentic.RunLog(Path(self.tmp.name) / "log.jsonl", MockModel())
        self.ws = agentic.Workspace(reviews, quality, args, MockModel(), Path(self.tmp.name), log)

    def tearDown(self):
        self.tmp.cleanup()

    def test_order_is_enforced(self):
        self.assertIn("error", self.ws.run("label_reviews", {}))
        self.assertIn("error", self.ws.run("compute_metrics", {}))
        brief = {"headline": "x", "summary": "y", "themes": []}
        self.assertIn("error", self.ws.run("submit_brief", brief))

    def test_bad_calls_are_refused(self):
        self.assertIn("error", self.ws.run("delete_everything", {}))
        self.assertIn("error", self.ws.run("profile_data", {"_invalid_json": "{"}))
        self.assertIn("error", self.ws.run("sample_reviews", {"unknown": 1}))

    def test_call_limits(self):
        themes = [{"id": f"t{i}", "name": f"T{i}", "definition": "d", "effort": 2} for i in range(4)]
        for _ in range(agentic.CALL_LIMITS["propose_codebook"]):
            self.assertTrue(self.ws.run("propose_codebook", {"themes": themes})["approved"])
        self.assertIn("limit", self.ws.run("propose_codebook", {"themes": themes})["error"])

    def test_revised_codebook_can_be_relabelled(self):
        themes = [{"id": f"t{i}", "name": f"T{i}", "definition": "d", "effort": 2} for i in range(4)]
        self.ws.run("propose_codebook", {"themes": themes})
        self.assertNotIn("error", self.ws.run("label_reviews", {}))
        self.assertIn("already labelled", self.ws.run("label_reviews", {})["error"])
        self.assertTrue(self.ws.run("propose_codebook", {"themes": themes})["approved"])
        self.assertIn("label_reviews", self.ws.run("compute_metrics", {})["error"])
        self.assertNotIn("error", self.ws.run("label_reviews", {}))  # a new codebook may be labelled again
        self.assertNotIn("error", self.ws.run("compute_metrics", {}))

    def test_refused_calls_do_not_use_up_limits(self):
        brief = {"headline": "x", "summary": "y", "themes": []}
        for _ in range(5):
            self.assertIn("No metrics", self.ws.run("submit_brief", brief)["error"])
        self.assertEqual(self.ws.calls.get("submit_brief", 0), 0)

    def test_unhedged_causes_get_one_repair_round(self):
        themes = [{"id": i, "name": n, "definition": d, "effort": e} for i, n, d, e, *_ in agentic.MOCK_THEMES]
        self.ws.run("propose_codebook", {"themes": themes})
        self.ws.run("label_reviews", {})
        facts = self.ws.run("compute_metrics", {})["themes_ranked"]
        brief = MockModel()._brief(facts)
        for t in brief["themes"]:
            t["root_cause_hypothesis"] = "The release broke the flow."  # stated as fact
        first = self.ws.run("submit_brief", brief)
        self.assertFalse(first["passed"])
        self.assertIn("hypotheses", first["problems"][0])
        second = self.ws.run("submit_brief", brief)  # only one repair round is asked for
        self.assertTrue(second["passed"])
        self.assertTrue(second["warnings"])

    def test_search(self):
        reviews, _ = load_reviews(SAMPLE)
        top = search_reviews(reviews, "otp sign up", 3)
        self.assertTrue(top and "otp" in top[0]["text"].lower())


class AgentRunTests(unittest.TestCase):
    def test_offline_agent_repairs_its_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = agentic.run_agent(make_args(tmp, "--mock-faults"))
            self.assertTrue(result["verified"])
            tools = [t["tool"] for t in result["trace"]]
            self.assertEqual(tools[0], "profile_data")
            self.assertEqual(tools.count("submit_brief"), 2)  # first attempt rejected, second passes
            self.assertEqual(result["trace"][-1]["status"], "ok")
            self.assertIn("## Agent steps", (result["run_dir"] / "memo.md").read_text(encoding="utf-8"))

    def test_stuck_agent_gets_a_hint_then_stops(self):
        class Stuck:
            name, tokens_used = "stuck", 0

            def __init__(self):
                self.n, self.saw_hint = 0, False

            def chat(self, messages, tools):
                self.n += 1
                self.saw_hint |= any(m["role"] == "user" and "failed with" in m["content"] for m in messages)
                return {"content": "", "tokens": 0, "tool_calls": [
                    {"id": f"c{self.n}", "name": "compute_metrics", "arguments": {}}]}

        stuck = Stuck()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(agentic, "MockAgent", lambda faults=False: stuck):
            with self.assertRaises(agentic.StopRun):
                agentic.run_agent(make_args(tmp))
        self.assertTrue(stuck.saw_hint)
        self.assertLessEqual(stuck.n, agentic.REPEAT_STOP)

    def test_agent_over_http_tool_calling(self):
        server = HTTPServer(("127.0.0.1", 0), FakeOpenAI)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {"LLM_API_KEY": "test-key", "LLM_BASE_URL": f"http://127.0.0.1:{server.server_port}",
               "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
        try:
            with mock.patch.dict(os.environ, env), tempfile.TemporaryDirectory() as tmp:
                result = agentic.run_agent(make_args(tmp, "--model", "openai"))
                self.assertTrue(result["verified"])
                self.assertIn("read_theme_reviews", [t["tool"] for t in result["trace"]])
                self.assertTrue(FakeOpenAI.seen_auth and all(a == "Bearer test-key" for a in FakeOpenAI.seen_auth))
                self.assertTrue(all(a and not a.startswith("Python-urllib") for a in FakeOpenAI.seen_agents))
        finally:
            server.shutdown()
            server.server_close()


class Refused(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = b"error code: 1010"
        self.send_response(403)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ContextTests(unittest.TestCase):
    def test_compaction_keeps_what_later_steps_need(self):
        def call(i, name, args):
            return {"role": "assistant", "content": None, "tool_calls": [
                {"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}

        def result(i, data):
            return {"role": "tool", "tool_call_id": f"c{i}", "content": json.dumps(data)}

        long = {"reviews": [{"id": str(k), "rating": 1, "text": "x" * 200} for k in range(20)]}
        metrics = {"themes_ranked": [{"id": "a"}], "issue_theme_ids": ["a"]}
        msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                call(1, "sample_reviews", {"n": 20}), result(1, long),
                call(2, "propose_codebook", {"themes": [{"id": "a", "definition": "d" * 400}]}), result(2, {"approved": True}),
                call(3, "compute_metrics", {}), result(3, metrics),
                call(4, "read_theme_reviews", {"theme_id": "a"}), result(4, {"theme_id": "a", "reviews": long["reviews"]}),
                call(5, "read_theme_reviews", {"theme_id": "b"}), result(5, {"theme_id": "b", "reviews": []})]
        out = agentic.compact_messages(msgs, keep_last=1)
        self.assertLess(agentic._approx_tokens(out), agentic._approx_tokens(msgs) / 3)
        self.assertEqual(json.loads(out[7]["content"]), metrics)  # latest metrics kept whole
        self.assertEqual(json.loads(out[9]["content"])["theme_id"], "a")
        self.assertIn("_note", out[4]["tool_calls"][0]["function"]["arguments"])
        self.assertEqual(out[11], msgs[11])  # newest result untouched


class TooLargeOnce(BaseHTTPRequestHandler):
    calls = 0

    def log_message(self, *args):
        pass

    def do_POST(self):
        TooLargeOnce.calls += 1
        self.rfile.read(int(self.headers["Content-Length"]))
        if TooLargeOnce.calls == 1:
            body, code = b'{"error":{"message":"Request too large for model on tokens per minute (TPM)"}}', 413
        else:
            body = json.dumps({"choices": [{"message": {"role": "assistant", "content": "ok"}}],
                               "usage": {"total_tokens": 5}}).encode()
            code = 200
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class FatalErrorTests(unittest.TestCase):
    def test_too_large_is_raised_not_retried(self):
        import llm
        server = HTTPServer(("127.0.0.1", 0), TooLargeOnce)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {"LLM_API_KEY": "k", "LLM_BASE_URL": f"http://127.0.0.1:{server.server_port}",
               "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
        try:
            with mock.patch.dict(os.environ, env), mock.patch.object(llm.time, "sleep") as sleep:
                model = llm.OpenAICompatModel()
                with self.assertRaises(llm.RequestTooLarge):
                    model.chat([{"role": "user", "content": "hi"}], [])
                self.assertEqual(model.chat([{"role": "user", "content": "hi"}], [])["content"], "ok")
                sleep.assert_not_called()
        finally:
            server.shutdown()
            server.server_close()

    def test_retry_uses_provider_hint(self):
        import llm
        self.assertEqual(llm._retry_wait(llm.RateLimited("x", 7.2), 0), 8)
        self.assertEqual(llm._retry_wait(RuntimeError("x"), 1), 20)

    def test_refused_request_is_not_retried(self):
        import llm
        server = HTTPServer(("127.0.0.1", 0), Refused)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {"LLM_API_KEY": "k", "LLM_BASE_URL": f"http://127.0.0.1:{server.server_port}",
               "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
        try:
            with mock.patch.dict(os.environ, env), mock.patch.object(llm.time, "sleep") as sleep:
                model = llm.OpenAICompatModel()
                with self.assertRaises(llm.FatalAPIError):
                    model.chat([{"role": "user", "content": "hi"}], [])
                with self.assertRaises(llm.FatalAPIError):
                    model.complete_json("t", "s", "p")
                sleep.assert_not_called()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
