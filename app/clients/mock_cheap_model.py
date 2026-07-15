"""
Mock 'cheap model' — fast and inexpensive, stands in for something like a
lightweight/mini-tier model. Good for classification/extraction/summarization.

Trigger words in the prompt (case-insensitive) force specific failure modes
on purpose, so those paths can be tested and demoed on demand:
  - "timeout_cheap" -> sleeps past this model's configured timeout
  - "refuse"         -> raises a refusal
  - "truncate"       -> returns finish_reason="length" (cut off mid-response)
"""
import asyncio
import random

from app.errors import ModelRefusalError

MODEL_NAME = "cheap"
PRICE_PER_MILLION_INPUT = 0.25
PRICE_PER_MILLION_OUTPUT = 1.25
NORMAL_LATENCY_RANGE = (0.25, 0.45)


async def call_cheap_model(prompt: str) -> dict:
    lower = prompt.lower()

    if "refuse" in lower:
        raise ModelRefusalError(
            "cheap model declined to answer",
            details={"model": MODEL_NAME, "reason": "policy_triggered"},
        )

    if "timeout_cheap" in lower:
        await asyncio.sleep(3.0)  # deliberately exceeds this model's 1.5s timeout
    else:
        await asyncio.sleep(random.uniform(*NORMAL_LATENCY_RANGE))

    prompt_tokens = max(1, len(prompt.split()))
    finish_reason = "length" if "truncate" in lower else "stop"
    completion_tokens = 15 if finish_reason == "stop" else 8  # cut off early

    response_text = (
        f"[cheap model] concise response to: {prompt[:60]}"
        if finish_reason == "stop"
        else f"[cheap model] concise response to: {prompt[:30]}..."  # visibly cut off
    )

    return {
        "text": response_text,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "finish_reason": finish_reason,
    }
