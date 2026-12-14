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

    def log_message(self, *args):
        pass

    def do_POST(self):
        FakeOpenAI.seen_auth.append(self.headers.get("Authorization"))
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
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
