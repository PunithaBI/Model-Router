"""
The core of Stage 2: a deterministic routing rule table, with per-model
timeouts and documented fallback behavior.

Routing rule table (deterministic — same task_type always routes the same
way, satisfying the acceptance gate "router decisions are deterministic and
documented"):

    classification   -> cheap   (fallback: strong)
    extraction       -> cheap   (fallback: strong)
    summarization    -> cheap   (fallback: strong)
    planning         -> strong  (fallback: none — already the strongest tier)
    reasoning        -> strong  (fallback: none — already the strongest tier)

Fallback behavior: if the PRIMARY model times out, we escalate once to the
fallback model. We do NOT retry on refusal (a refusal is a deliberate
decision, retrying the same input won't change it) — this mirrors the
Stage 1 lesson that timeouts and transient failures need different handling.
"""
import asyncio
import time

from app.clients.mock_cheap_model import call_cheap_model
from app.clients.mock_strong_model import call_strong_model
from app.errors import AllModelsFailedError, ModelRefusalError, ModelTimeoutError
from app.services.pricing import calculate_cost
from app.services.task_classifier import infer_task_type
from app.services.trained_router import predict_with_classifier

ROUTING_TABLE = {
    "classification": {"primary": "cheap", "fallback": "strong"},
    "extraction": {"primary": "cheap", "fallback": "strong"},
    "summarization": {"primary": "cheap", "fallback": "strong"},
    "planning": {"primary": "strong", "fallback": None},
    "reasoning": {"primary": "strong", "fallback": None},
}

MODEL_FUNCTIONS = {
    "cheap": call_cheap_model,
    "strong": call_strong_model,
}

MODEL_TIMEOUTS = {
    "cheap": 1.5,
    "strong": 3.0,
}


async def _call_model_with_timeout(model: str, prompt: str) -> dict:
    fn = MODEL_FUNCTIONS[model]
    timeout = MODEL_TIMEOUTS[model]
    try:
        return await asyncio.wait_for(fn(prompt), timeout=timeout)
    except asyncio.TimeoutError:
        raise ModelTimeoutError(
            f"{model} model did not respond within {timeout}s",
            details={"model": model, "timeout_seconds": timeout},
        )


async def route_and_complete(task_type: str | None, prompt: str, force_model: str | None = None) -> dict:
    """
    Returns a dict with everything needed to build a CompletionResponse and
    a RequestLog row: resolved_task_type, model_used, fallback_used,
    routing_reason, the model's output, token counts, cost, and latency.

    IMPORTANT: when task_type is explicitly supplied, the decision comes
    from ROUTING_TABLE (tier 1a) — deterministic and documented, as designed.

    When task_type is OMITTED, the actual cheap/strong decision comes from
    the TRAINED CLASSIFIER (tier 3) directly — measured as the most accurate
    of the four methods against the eval set (100% vs. table's 50%). A
    human-readable task_type label is still attached via keyword matching,
    for display/logging purposes only — it does NOT drive the routing
    decision in this path, specifically because the keyword-only fallback
    was found to mislabel prompts as 'classification' too often to be
    trusted as the actual decision-maker.
    """
    detection_note = ""

    if task_type is None:
        inferred_label, label_note = infer_task_type(prompt)
        primary_model, classifier_note, confidence = predict_with_classifier(prompt)
        task_type = inferred_label
        detection_note = (
            f"{label_note}; model choice made by tier-3 trained classifier "
            f"(confidence={confidence}); "
        )
        fallback_model = None if force_model else ROUTING_TABLE[task_type]["fallback"]
        primary_model = force_model or primary_model
    else:
        rule = ROUTING_TABLE[task_type]
        primary_model = force_model or rule["primary"]
        fallback_model = None if force_model else rule["fallback"]

    routing_reason = detection_note + (
        f"forced to '{primary_model}' via force_model override"
        if force_model
        else f"task_type='{task_type}' routes to '{primary_model}'"
        + (" per routing table" if detection_note == "" else " (tier-3 decision)")
    )

    start = time.monotonic()
    fallback_used = False
    model_used = primary_model

    try:
        result = await _call_model_with_timeout(primary_model, prompt)
    except ModelTimeoutError:
        if fallback_model is None:
            raise  # no fallback configured for this task type — fail closed
        fallback_used = True
        model_used = fallback_model
        routing_reason += f"; '{primary_model}' timed out, escalated to fallback '{fallback_model}'"
        try:
            result = await _call_model_with_timeout(fallback_model, prompt)
        except ModelTimeoutError as exc:
            raise AllModelsFailedError(
                f"both '{primary_model}' and fallback '{fallback_model}' timed out",
                details={"primary": primary_model, "fallback": fallback_model},
            ) from exc
    except ModelRefusalError:
        raise  # refusals are not retried — fail closed immediately, no fallback

    latency = round(time.monotonic() - start, 3)
    cost = calculate_cost(model_used, result["prompt_tokens"], result["completion_tokens"])

    return {
        "task_type": task_type,
        "model_used": model_used,
        "fallback_used": fallback_used,
        "routing_reason": routing_reason,
        "response_text": result["text"],
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "cost_usd": cost,
        "latency_seconds": latency,
        "finish_reason": result["finish_reason"],
    }
