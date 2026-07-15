"""Proves cost and latency are captured for every run, and that the cheap
model really is cheaper and faster than the strong model — the core
'token economics' claim of Stage 2."""
import pytest

from app.services.pricing import calculate_cost
from app.services.router import route_and_complete


@pytest.mark.asyncio
async def test_every_result_has_cost_and_latency_captured():
    result = await route_and_complete("classification", "Categorize this ticket.")
    assert result["cost_usd"] > 0
    assert result["latency_seconds"] > 0
    assert result["prompt_tokens"] > 0
    assert result["completion_tokens"] > 0


@pytest.mark.asyncio
async def test_cheap_model_is_actually_cheaper_than_strong_for_same_prompt():
    prompt = "Summarize the quarterly report in one sentence."
    cheap_result = await route_and_complete("classification", prompt, force_model="cheap")
    strong_result = await route_and_complete("classification", prompt, force_model="strong")

    assert cheap_result["cost_usd"] < strong_result["cost_usd"], (
        "cheap model should cost less than strong model for an equivalent prompt"
    )


@pytest.mark.asyncio
async def test_cheap_model_is_actually_faster_than_strong():
    prompt = "Quick task, no trigger words."
    cheap_result = await route_and_complete("classification", prompt, force_model="cheap")
    strong_result = await route_and_complete("classification", prompt, force_model="strong")

    assert cheap_result["latency_seconds"] < strong_result["latency_seconds"]


def test_calculate_cost_matches_manual_math():
    # cheap model: $0.25/M input, $1.25/M output
    cost = calculate_cost("cheap", prompt_tokens=1_000_000, completion_tokens=1_000_000)
    assert cost == pytest.approx(0.25 + 1.25, abs=1e-6)
