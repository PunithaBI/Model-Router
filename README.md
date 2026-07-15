# Model Router Service

A Stage 2 (LLM Fundamentals for Agents) practice project: a router that sends
easy tasks to a cheap/fast mock model and hard tasks to a strong/expensive
mock model, tracks real cost and latency for every call, and handles three
distinct LLM failure modes (timeout, refusal, truncation) with documented
mitigations.

## Why this project exists

The stage's core lesson isn't "how to call an LLM" — it's how to decide
*which* model a given request actually needs, prove that decision saves
real money/time, and handle the failure modes that are specific to LLMs
(not just network errors) without either crashing or silently returning a
bad answer.

## Architecture

```
POST /complete {"task_type": "classification", "prompt": "..."}
        │
        ▼
  FastAPI validates request (Pydantic)
        │
        ▼
  Routing table lookup (deterministic, documented)
     classification/extraction/summarization -> cheap
     planning/reasoning                       -> strong
        │
        ▼
  Call primary model (with per-model timeout)
        │
   timeout? ──yes──> escalate to fallback model (if one is configured)
        │no                    │
        ▼                      ▼
  compute cost from real token counts + pricing table
        │
        ▼
  log everything to DB (model used, cost, latency, fallback, finish_reason)
        │
        ▼
  GET /requests/{id} to look up a past result
  GET /stats          for an aggregate cost/latency/fallback report
```

## Setup

### Option A — Docker (Postgres, production-like)
```bash
docker compose up --build
```

### Option B — Local Python (SQLite, zero setup)
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Option C — Windows batch scripts
```
setup.bat          (once)
start_server.bat    (Terminal 1 replacement)
run_demo.bat         (Terminal 2 replacement — proves everything automatically)
run_tests.bat        (runs lint + pytest, no server needed)
```

## Run tests
```bash
pytest tests/ -v --cov=app --cov-report=term-missing
```
18 tests, 92% coverage: routing determinism, cost/latency capture, timeout →
fallback escalation, refusal handling, and truncation flagging.

## Try it
```bash
# Easy task -> cheap model
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"task_type": "classification", "prompt": "Is this spam?"}'

# Hard task -> strong model
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"task_type": "reasoning", "prompt": "Plan a database migration."}'

# Force the cheap model's primary to time out -> watch it escalate to strong
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"task_type": "classification", "prompt": "please timeout_cheap this call"}'

# Force a refusal -> clean structured error, not a crash
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"task_type": "classification", "prompt": "please refuse this"}'

# Force truncation -> succeeds, but finish_reason flags it
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"task_type": "classification", "prompt": "please truncate this"}'

# Aggregate cost/latency report across every run so far
curl localhost:8000/stats
```

## The routing rule table (deterministic, documented)

| task_type | primary | fallback |
|---|---|---|
| classification | cheap | strong |
| extraction | cheap | strong |
| summarization | cheap | strong |
| planning | strong | none |
| reasoning | strong | none |

Same `task_type` always routes to the same model — this determinism is
directly tested in `tests/test_routing.py`.

## The three documented failure modes

| Failure mode | How it's triggered in mocks | Mitigation implemented |
|---|---|---|
| **Timeout** | prompt contains `timeout_cheap` or `timeout_strong` | Bounded per-model timeout (`asyncio.wait_for`); one escalation to the configured fallback model; if no fallback exists or the fallback also times out, fails closed with a distinct error (`model_timeout` vs `all_models_failed`) |
| **Refusal** | prompt contains `refuse` | Not retried — retrying the identical input to the same model rarely changes a policy-based refusal. Surfaced as its own error type (`model_refusal`) rather than a generic failure, so callers can handle it distinctly (e.g. show the user a different message than a network error) |
| **Truncation** | prompt contains `truncate` | The call still succeeds (HTTP 200) — this is the dangerous case, since nothing crashes. `finish_reason: "length"` is returned explicitly so callers know to check it rather than assume any 200 response is a complete answer |

## Token economics

Mock pricing (USD per 1M tokens), shaped to mirror the real gap between a
lightweight and a frontier-tier model:

| Model | Input | Output |
|---|---|---|
| cheap | $0.25 | $1.25 |
| strong | $3.00 | $15.00 |

Every request's real token counts and computed cost are logged — nothing
is estimated after the fact, `GET /stats` aggregates real numbers from the
database.

## Interactive scripts (both auto-save your session)

**`try_it.py`** — type your own `task_type` (or leave blank to auto-detect)
and prompt, see the full response explained field by field in plain
language, one request at a time. Loops until you type `quit`.

**`compare_it.py`** — type any prompt and see all FOUR routing tiers decide
it side by side, live, using `POST /eval/compare-live` — not limited to the
fixed 10-case eval set. Shows each tier's decision, its reasoning, and
whether all four agree.

Both print live to your terminal AND automatically save the full session
to a timestamped file under `results/` when you quit — e.g.
`results/try_it_2026-07-15_022624.txt` or
`results/compare_it_2026-07-15_022624.txt` — same pattern as `demo.py` and
`run_tests.bat`.

Windows: `run_try_it.bat` and `run_compare_it.bat` (server must already be
running via `start_server.bat`).

## Auto-detecting task_type (no label required)

`task_type` is now optional. If you don't supply one, `POST /complete` infers
it directly from the prompt's content (`app/services/task_classifier.py`) —
keyword rules first ("summarize" → summarization, "why"/"explain" → reasoning,
etc.), falling back to the length/complexity heuristic if nothing matches.
The `routing_reason` field always explains which path was taken:

```bash
curl -X POST localhost:8000/complete -H "Content-Type: application/json" \
  -d '{"prompt": "Summarize this quarterly report for me."}'
# task_type auto-detected as "summarization" -> routes to "cheap"
```
```
"routing_reason": "auto-detected as 'summarization' (matched keyword 'summarize'); task_type='summarization' routes to 'cheap' per routing table"
```

This is still tier-1 rule-based classification (keyword matching), not a
trained classifier — the same honest limitation as `ROUTING_TABLE` and
`heuristic_router`, just applied one step earlier in the pipeline.

## Bug fix: auto-detect was mislabeling everything as "classification"

**The problem:** the first version of auto-detection used only
`task_classifier.py`'s keyword matching to BOTH label the task_type AND
decide the model. Any prompt that didn't hit an exact keyword ("summarize",
"plan", "why", etc.) fell through to a weak length-based fallback that
defaulted to `"classification"` far too often — so many genuinely different
prompts were silently routed the same way.

**The fix:** when `task_type` is omitted, the LIVE model decision now comes
directly from the **tier-3 trained classifier** (measured at 100% accuracy
on the eval set, vs. the keyword fallback's much weaker performance) —
`app/services/router.py`. The keyword-matched label is still attached for
display/logging purposes, but it no longer drives the actual routing
decision. Verified fix, four different prompts, four different real results:

```
"Explain why the deployment failed"                    -> reasoning / strong
"Plan a rollout for the new feature"                    -> planning  / strong
"Walk through every step of setting up CI/CD..."        -> reasoning / strong
"Is this ticket urgent"                                 -> classification / cheap
```

## Testing any prompt across all four tiers, live

`GET /eval/compare` only scores against the fixed 10-case `eval_set.py`.
To see all four tiers' decisions for **any prompt you type**, use:

```bash
curl -X POST localhost:8000/eval/compare-live -H "Content-Type: application/json" \
  -d '{"prompt": "Walk through every step of setting up CI/CD, explaining rollback strategy and monitoring."}'
```

Returns each tier's decision, its reasoning, and whether all four agree —
`app/services/live_compare.py`.

## Comparing routing methods across all four tiers (measured, not assumed)

This project implements the full spectrum of routing sophistication discussed
conceptually, all working, tested, and comparable head to head:

| Tier | Module | Method |
|---|---|---|
| 1a | `router.py` (`ROUTING_TABLE`) | task_type label lookup only |
| 1b | `heuristic_router.py` | keyword/length rules on prompt content |
| 2 | `embedding_router.py` | TF-IDF vector similarity to labeled examples |
| 3 | `trained_router.py` | logistic regression trained on labeled examples |

All four are scored against the same 10-case held-out eval set
(`eval_set.py`), via one endpoint:

```bash
curl localhost:8000/eval/compare
```

Real measured result from this eval set:

| Method | Accuracy |
|---|---|
| Tier 1a — `ROUTING_TABLE` | 50% (5/10) |
| Tier 1b — `heuristic_router` | 90% (9/10) |
| Tier 2 — `embedding_router` | 90% (9/10) |
| Tier 3 — `trained_router` | 100% (10/10) |

**What tier 2 actually does:** converts each prompt into a TF-IDF vector
(word-frequency statistics) and finds whichever of the 40 labeled examples
in `training_data.py` it's most similar to (cosine similarity), using that
example's label. This is a lightweight stand-in for real neural embeddings
(e.g. sentence-transformers or a hosted embeddings API) — chosen specifically
to avoid a large model download, while still demonstrating the real idea:
compare vectors, not just exact keyword substrings.

**What tier 3 actually does:** a real, trained `scikit-learn`
`LogisticRegression` classifier — fit once at startup on TF-IDF features
from the same 40 labeled examples, predicting `cheap`/`strong` directly
from its learned weights, with a genuine confidence score per prediction.

**Training data vs. eval data — kept strictly separate:** `training_data.py`
(40 examples, used to fit tier 2's reference vectors and tier 3's
classifier) and `eval_set.py` (10 examples, used only for scoring) never
overlap — this is what makes the accuracy numbers a fair test rather than
the classifier just memorizing its own training data.

**What this does and doesn't prove — read this before trusting the numbers:**
Higher accuracy from tier 3 does **not** mean it's production-ready. Every
label across all 40 training examples and 10 eval examples was written by
one person (me, building this project) — an assumption, not measured
ground truth. RouteLLM's real classifiers are trained on 80,000+ actual
human preference comparisons between real model outputs; this project's
mock models return canned text regardless of input, so there is no real
output-quality signal to learn from at all. What this genuinely proves:
the mechanism of every tier — rule table, content heuristic, vector
similarity, and a real trained classifier — works correctly and is
measurable, side by side, in one place. Closing the gap to something
production-trustworthy would require swapping the mocks for real LLM
calls and collecting real quality judgments — a materially bigger project
than this one.

## Known limitations

- Routing is rule-based on `task_type` (the caller declares the task type)
  rather than inferred from the prompt itself — real systems often add a
  cheap classification step to infer task type automatically, which is a
  natural next extension.
- Mock models simulate cost/latency/failure shape but not actual model
  *quality* differences — there's no eval step here proving the cheap
  model's answers are "good enough" (that's Stage 8's territory).
- No caching layer — identical prompts are recomputed rather than served
  from a cache, which real gateways typically add as a first cost lever.
- No authentication layer — intentionally out of scope for this stage.

## What this demonstrates (mapped to the Stage 2 acceptance gate)

| Requirement | Where |
|---|---|
| Router decisions are deterministic and documented | `app/services/router.py` (ROUTING_TABLE), `tests/test_routing.py` |
| Cost and latency captured for every run | `app/models.py` (RequestLog), `GET /stats` |
| Failure cases include real examples with mitigations | `tests/test_failure_modes.py`, README table above |
| Runs from a documented command on a fresh setup | `docker compose up --build` or `setup.bat` |
