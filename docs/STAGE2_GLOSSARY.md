# Stage 2 Glossary (Updated) — LLM Fundamentals for Agents

Every term from Stage 2, including the extended routing-tier comparison work
(tier 2 embeddings, tier 3 trained classifier, live comparison). Organized by
topic. This supersedes the original Stage 2 glossary — new sections are
marked **NEW**.

---

## Context & Prompts

**Context** — everything sent to an LLM in one call: system rules, developer
instructions, the user's message, tool results, and memory/history.

**System prompt** — the rules you set for how the model should behave.

**Instruction conflict** — when the system prompt and user request disagree,
causing unpredictable behavior about which one the model follows.

**Stale context** — the model acting on outdated information because context
wasn't refreshed to reflect the current state.

---

## Token Economics

**Token** — the basic billing/measurement unit for LLMs; roughly ¾ of a word.

**Prompt tokens** — tokens in everything sent to the model.

**Completion tokens** — tokens in the model's response.

**Cost estimation** — calculating expected spend before/during a run, based
on real token counts and a pricing table.

---

## Model Routing — The Five Tiers

**Model routing** — deciding which model handles a given request, instead of
sending everything to one (usually most expensive) model.

**Tier 1a — Rule-based / label lookup** — a fixed dictionary mapping a known
label (like `task_type`) directly to a model. Deterministic, near-zero
overhead, but only as accurate as the label it's given. (`ROUTING_TABLE`)

**Tier 1b — Heuristic (content rules)** — simple, hand-written rules that
look at the *content* of a prompt itself (word count, specific keywords)
rather than trusting a caller-supplied label. Still human-written rules, just
one level more content-aware than tier 1a. (`heuristic_router.py`)

**Tier 2 — Embedding / vector similarity routing** — converts a prompt into
a numeric vector, then finds the closest-matching example from a labeled
reference set (cosine similarity), using that example's label as the
decision. (`embedding_router.py`)

**Tier 3 — Trained classifier routing** — a real machine learning model
(e.g. logistic regression) trained in advance on labeled examples, predicting
the routing decision directly from its learned weights rather than comparing
to examples live. (`trained_router.py`)

**Tier 4 — Cascade / try-then-verify routing** — don't predict difficulty
upfront at all; actually run the cheap model first, check its output quality
(confidence, consistency, a verifier step), and only escalate to a stronger
model if that check fails. **Not built in this project** — would require the
mock models to have real, checkable quality signals.

**Tier 5 — LLM-as-judge / full decision engine** — using a full model call
(or a sophisticated internal-behavior-aware system) just to decide routing.
Most accurate in theory, but adds a full extra inference round-trip —
usually not worth the latency/cost except in high-stakes, low-volume cases.
**Not built in this project.**

**Routing table / routing rules** — an explicit, documented mapping of
task type → model (tier 1a specifically).

**Deterministic routing** — the same input always routes to the same model.

**Fallback model** — a backup model to escalate to if the primary fails.

**Escalation** — moving a failed/timed-out request from primary to fallback.

**Fail closed** — stopping and returning a clear error when there's no
fallback left, rather than guessing or retrying forever.

---

## NEW — Vectors, Similarity & Machine Learning (Tiers 2 & 3)

**Vector** — a list of numbers representing something (like a piece of text)
in a way that can be mathematically compared to other vectors.

**Embedding** — a vector specifically designed to capture the *meaning* of
text, usually produced by a trained neural network (e.g. sentence-transformers,
or a hosted embeddings API). Similar meanings produce similar (nearby)
vectors, even with completely different wording.

**TF-IDF (Term Frequency–Inverse Document Frequency)** — a lighter-weight,
non-neural way of turning text into a vector, based on word frequency
statistics rather than learned meaning. Used in this project's tier 2 as a
dependency-light stand-in for real neural embeddings — it captures word
overlap and importance, but not true semantic understanding (e.g. it won't
necessarily know "difficult" and "complex" are related unless they actually
co-occur in the reference examples).

**Cosine similarity** — a standard way to measure how "close" two vectors
are in meaning/direction, used to find the nearest-matching reference
example in tier 2.

**Reference set / training data** — a set of example prompts with known,
correct labels, used to either compare against live (tier 2) or learn from
directly (tier 3). (`training_data.py` — 40 hand-labeled examples in this
project)

**Held-out eval set** — a separate set of labeled examples used ONLY to
*measure* accuracy, never used for training/reference — keeping this
separate from the training data is what makes an accuracy score trustworthy
rather than the system just memorizing its own examples. (`eval_set.py` —
10 examples, kept fully separate from `training_data.py`)

**Trained classifier** — a machine learning model (here, `LogisticRegression`
from scikit-learn) that has been fit to a training dataset, so its internal
weights directly predict an outcome (cheap/strong) from new input, without
comparing to stored examples at request time.

**Logistic regression** — a simple, well-established machine learning
algorithm often used for classification (predicting one of a fixed set of
categories) — the algorithm actually used in this project's tier 3.

**Confidence score** — a trained model's own estimate of how sure it is
about a specific prediction, typically a number between 0 and 1 (or 0-100%).

**Ground truth** — the "actually correct" answer a system's predictions are
measured against. In real systems like RouteLLM, ground truth comes from
real human preference judgments; in this project's toy tiers 2/3, it comes
from one person's hand-written labels — an important, explicitly documented
limitation.

---

## Latency

**Latency** — how long a request takes to get a response.

**Latency budget** — a maximum acceptable response time per task type.

**Router overhead** — the extra time a routing decision itself takes before
the actual model call starts (tier 1: <1ms, tier 2: ~5ms, tier 3: fast at
inference time but requires an offline training step, tier 5: a full extra
model call, often hundreds of milliseconds to seconds).

---

## Failure Modes (LLM-specific)

**Hallucination** — the model states something false, confidently, with no
signal of uncertainty.

**Refusal** — the model declines to answer; not retried, since retrying the
same input rarely changes a policy-based decision. Surfaced as its own
distinct error type.

**Truncation** — the response is cut off from hitting the token limit;
dangerous because the call still "succeeds" (HTTP 200) — must check
`finish_reason` explicitly to catch it.

**Finish reason** — the field distinguishing `"stop"` (completed naturally)
from `"length"` (cut off).

**Retry exhaustion** — giving up after the maximum allowed retries and
failing closed rather than retrying forever.

---

## NEW — Auto-Detection & Live Comparison

**Task classification (auto-detection)** — inferring what *kind* of task a
prompt represents (classification/extraction/summarization/planning/
reasoning) directly from its content, instead of requiring the caller to
supply that label. (`task_classifier.py`)

**Label vs. decision** — an important distinction this project's bug fix
made explicit: a human-readable category name (like `"reasoning"`) attached
to a request for *display/logging* purposes is not the same thing as the
*actual mechanism* that decides which model handles the request. Conflating
the two was the root cause of the "everything routes to classification" bug.

**Live comparison** — running all routing tiers against a single, arbitrary,
user-provided prompt in real time — as opposed to only scoring against a
fixed, pre-built eval set. (`live_compare.py`, the `POST /eval/compare-live`
endpoint)

---

## Orchestration & Production Concerns

**Orchestration** — coordinating multiple LLM calls, tools, and routing
decisions together into one coherent system.

**Observability (for routing)** — being able to see *why* each routing
decision was made after the fact, not just whether it succeeded.

**Eval / evaluation** — systematically checking whether output is actually
correct, rather than assuming success means correctness.

**Cost tracking / cost report** — an aggregated view of total spend, spend
per model, and fallback rate across many requests. (`GET /stats`)

---

## Quick self-test

- What's the mechanical difference between tier 2 (embedding similarity) and tier 3 (trained classifier) — they both use "vectors," so what actually changes?
- Why does a held-out eval set need to be kept separate from training data?
- Why was the "task_type label vs. actual routing decision" distinction the real root cause of the classification-everywhere bug?
- Why is tier 4 (cascade) fundamentally a different strategy than tiers 1-3, rather than just "one tier more sophisticated"?
- Why would tier 5 (LLM-as-judge) rarely make sense for a high-volume consumer product, even though it's theoretically the most accurate?
