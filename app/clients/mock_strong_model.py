"""
Mock 'strong model' — slower and more expensive, stands in for a frontier-tier
model. Used for planning/reasoning, and as the fallback when the cheap model
fails.

Same refuse/truncate trigger words as the cheap model, but its OWN timeout
trigger ("timeout_strong") so escalating from cheap->strong on a timeout
doesn't accidentally also time out the fallback.
"""
import asyncio
import random

from app.errors import ModelRefusalError

MODEL_NAME = "strong"
PRICE_PER_MILLION_INPUT = 3.00
PRICE_PER_MILLION_OUTPUT = 15.00
NORMAL_LATENCY_RANGE = (0.9, 1.3)


async def call_strong_model(prompt: str) -> dict:
    lower = prompt.lower()

    if "refuse" in lower:
        raise ModelRefusalError(
            "strong model declined to answer",
            details={"model": MODEL_NAME, "reason": "policy_triggered"},
        )

    if "timeout_strong" in lower:
        await asyncio.sleep(5.0)  # deliberately exceeds this model's 3.0s timeout
    else:
        await asyncio.sleep(random.uniform(*NORMAL_LATENCY_RANGE))

    prompt_tokens = max(1, len(prompt.split()))
    finish_reason = "length" if "truncate" in lower else "stop"
    completion_tokens = 60 if finish_reason == "stop" else 25

    response_text = (
        f"[strong model] detailed, multi-step response to: {prompt[:60]}"
        if finish_reason == "stop"
        else f"[strong model] detailed response to: {prompt[:30]}..."
    )

    return {
        "text": response_text,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "finish_reason": finish_reason,
    }
