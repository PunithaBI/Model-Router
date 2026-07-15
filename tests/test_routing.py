"""Proves routing is deterministic: same task_type always routes the same
way, easy tasks go cheap, hard tasks go strong."""
import pytest

from app.services.router import route_and_complete


@pytest.mark.asyncio
async def test_classification_routes_to_cheap_model():
    result = await route_and_complete("classification", "Is this spam or not spam?")
    assert result["model_used"] == "cheap"
    assert result["fallback_used"] is False


@pytest.mark.asyncio
async def test_reasoning_routes_to_strong_model():
    result = await route_and_complete("reasoning", "Plan a 3-step migration strategy.")
    assert result["model_used"] == "strong"
    assert result["fallback_used"] is False


@pytest.mark.asyncio
async def test_routing_is_deterministic_across_repeated_calls():
    results = [await route_and_complete("extraction", "Extract the date from this text.") for _ in range(5)]
    models_used = {r["model_used"] for r in results}
    assert models_used == {"cheap"}, "same task_type must always route to the same model"


@pytest.mark.asyncio
async def test_force_model_overrides_routing_table():
    result = await route_and_complete("classification", "Simple task", force_model="strong")
    assert result["model_used"] == "strong"
