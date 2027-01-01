# Customer Insights Agent (Python)

Turns a CSV of customer reviews into an answer-first, prioritised brief, and checks its own output before delivering it.

Two entry points: `agent.py` runs a fixed 9-step pipeline; `agentic.py` lets the model choose its own steps with tools, inside the same guardrails.

**Design rule:** the model labels text and writes prose; code does every count, interval, ranking and check; a human approves the theme list before anything is counted.

**Real-data runs:** 250 Play Store reviews each of WhatsApp ([memo](examples/whatsapp_run/memo.md)) and Swiggy ([memo](examples/swiggy_run/memo.md)); all hard checks passed. A **live agentic run** on Groq is in [`examples/swiggy_live_run/memo.md`](examples/swiggy_live_run/memo.md). An offline demo run on illustrative data is in [`examples/sample_run/memo.md`](examples/sample_run/memo.md).

## Ways to run the pipeline (`agent.py`)

| Mode | Command flag | Needs | Use it for |
| --- | --- | --- | --- |
| Mock | `--model mock` | Nothing | Checking your CSV loads and the pipeline works (keyword rules, not real analysis) |
| OpenAI-compatible (Groq free tier) | `--model openai` | `LLM_API_KEY` (free from console.groq.com) | Live analysis at no cost |
| Claude | `--model claude` | `pip install anthropic` and `ANTHROPIC_API_KEY` | Live analysis of your own data |
| Replay | `--model replay --replay-dir <folder>` | A folder with `codebook.json`, `labels.json`, `brief.json` | Re-running recorded model responses through the full pipeline, so results can be reproduced and audited |

### Check your file (no API key)

```bash
cd agent
python agent.py --data sample_reviews.csv --company "FreshBite" \
  --question "Why are we losing repeat customers?" --model mock --auto-approve
```

The memo and every intermediate file land in `runs/<run id>/`.

### Live run with Claude

1. Create a key at console.anthropic.com and run `pip install anthropic`.
2. Set the key in your terminal (never commit it):
   - macOS or Linux: `export ANTHROPIC_API_KEY=your-key`
   - Windows PowerShell: `$env:ANTHROPIC_API_KEY="your-key"`
3. Run without `--auto-approve`, so you review the theme list:

```bash
python agent.py --data my_reviews.csv --company "Your company" \
  --question "What should we fix first?" --model claude
```

Override the model with `--model-name` or the `CLAUDE_MODEL` environment variable.

### Replay

`--model replay` reads the model's three outputs from a folder instead of calling an API. Everything else (verification, counting, intervals, scoring, brief checks) runs exactly as in a live run, and two replays of the same folder give identical numbers. An optional `source.txt` in the folder names who produced the responses; it is printed in the memo.

## Agentic mode (`agentic.py`)

`agent.py` runs a fixed 9-step pipeline. `agentic.py` hands the plan to the model: an orchestrator decides its next step by calling tools, while the harness keeps every safety rule of the pipeline.

**Tools the agent can call**

| Tool | What it does (all real work in code) |
| --- | --- |
| `profile_data` | Data quality report: usable reviews, what was removed, which columns exist |
| `sample_reviews` | A fixed sample, or reviews matching a query |
| `search_reviews` | Keyword (BM25) retrieval across reviews, optionally inside one theme |
| `propose_codebook` | Proposes themes; a human approves, edits or rejects them |
| `label_reviews` | Runs a separate labelling sub-agent in batches and verifies every label; returns a summary |
| `compute_metrics` | Shares, intervals, ratings, churn and priority, computed in code |
| `read_theme_reviews` | Reviews in one theme, worst first, to investigate causes |
| `submit_brief` | Checks the brief; the run ends only when it passes |

**What the harness enforces**

- **Order:** no labelling before an approved codebook, no metrics before labels, no brief before metrics.
- **Limits:** 40 steps, a token budget, up to 3 codebook proposals (each approved one can be labelled once) and 3 brief submissions. Refused calls never use up a limit; if the agent repeats the same failing call, it gets a hint, and the run stops after 4 repeats.
- **Grounding:** the model never writes numbers; quotes must be verbatim; unknown tools and bad arguments are refused.
- **Small context:** labelling happens in a sub-agent with a fresh prompt, so only summaries reach the orchestrator. Older tool results are shrunk automatically to keep each request under about 4,000 tokens (`--context-tokens`); if a provider still says a request is too large, the agent shrinks the conversation and retries once.
- **Audit trail:** every tool call is logged in `run_log.jsonl` and `agent_trace.json`, and listed under "Agent steps" in the memo.

**Run it offline (scripted orchestrator, no key)**

```bash
python agentic.py --data sample_reviews.csv --company "FreshBite" \
  --question "Why are we losing repeat customers?" --model mock --auto-approve
```

Add `--mock-faults` to watch the harness reject a brief containing a model-written number and the agent fix it.

**Run it live for free with Groq**

1. Create a free key at console.groq.com (no card needed).
2. Set it in your terminal (never commit it):
   - macOS or Linux: `export LLM_API_KEY=your-key`
   - Windows PowerShell: `$env:LLM_API_KEY="your-key"`
3. Run without `--auto-approve`, so you approve the themes:

```bash
python agentic.py --data my_reviews.csv --company "Your company" \
  --question "What should we fix first?" --model openai
```

Defaults: `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=openai/gpt-oss-120b`. Any OpenAI-compatible API works by changing those two variables. Free-tier limits are small (about 8,000 tokens a minute), so labelling runs in batches of 15, and the agent waits as long as the provider asks when it is rate-limited. A run of about 100 reviews takes roughly 10 to 20 minutes on the free tier.

## Your CSV

Only two columns are required: an id and the review text. Extra columns unlock more metrics.

| Column (any of these names) | Required | Unlocks |
| --- | --- | --- |
| `review_id`, `id` | yes | Citations |
| `text`, `review`, `comment`, `content`, `feedback` | yes | Everything |
| `rating`, `stars`, `score` (1–5) | no | Rating gap, impact from ratings, full confidence |
| `date` (YYYY-MM-DD) | no | 30-day trend |

Name columns (`user_name`, `author`, …) are dropped automatically. Missing columns are skipped and noted in the memo; nothing is invented.

## The 9 steps

| Step | Done by | What happens |
| --- | --- | --- |
| 1 Load and clean | Code | Dedupe, drop near-copies and one- or two-word reviews, mask emails and phone numbers, flag prompt injection, stop if under 30 usable reviews |
| 2 Propose codebook | Model | 5 to 8 themes from a fixed 30-review sample |
| 3 Approve codebook | You | Approve, edit `codebook.json`, or reject with feedback (2 rejections stop the run) |
| 4 Label reviews | Model | Theme, sentiment, journey stage, churn intent, verbatim evidence; batches of 20 |
| 5 Verify labels | Code | Theme in codebook, valid fields, evidence word for word; failures are redone up to 2 times |
| 6 Aggregate and score | Code | Share, 95% Wilson interval, rating gap, churn share, trend, RICE-style priority |
| 7 Write the brief | Model | Headline, hypotheses, impact, action, owner, KPI, with no numbers |
| 8 Check the brief | Code | No model-written numbers, no money claims, owner and KPI for every issue; redone up to 2 times |
| 9 Deliver | Code | `memo.md` with tables, evidence and an evaluation report |

## Files in a run folder

`quality_report.json`, `codebook.json`, `labels.json`, `metrics.json`, `metrics.csv`, `brief.json`, `eval_report.json`, `memo.md`, and `run_log.jsonl` (every step with time, model and tokens used).

## Human evaluation (do this once)

```bash
python compare_gold.py template --data my_reviews.csv --out gold.csv   # 50 reviews to label yourself
python compare_gold.py score --gold gold.csv --labels runs/<run id>/labels.json
```

It reports agreement and Cohen's kappa (0.6 or more is a common bar for good agreement).

## Tests

```bash
python -m unittest discover tests
```

## Options

`--min-reviews 30` · `--batch-size 20` · `--max-tokens 400000` (budget cap) · `--runs-dir runs` · `--mock-faults` (mock only: injects bad quotes to show the retry loop)

## Limits

- The checks prove grounding (every quote and number traces to data), not that a theme is the right one; the human codebook review and gold-set comparison cover that.
- Under 100 reviews, results are marked directional.
- Effort scores are model judgments, marked "validate with the team".
- Names written inside review text are not masked; drop such reviews or redact them first.

See [AGENT_SPEC.md](AGENT_SPEC.md) for the persona, grounding rules, guardrails and success criteria.
