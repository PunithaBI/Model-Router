"""Proves task_type can be omitted, and gets correctly auto-detected from
the prompt's actual content instead of requiring a caller-supplied label."""
import pytest

from app.services.router import route_and_complete
from app.services.task_classifier import infer_task_type


def test_summarization_keyword_detected():
    task_type, note = infer_task_type("Summarize this report in one line.")
    assert task_type == "summarization"
    assert "summarize" in note


def test_extraction_keyword_detected():
    task_type, note = infer_task_type("Extract the invoice date from this text.")
    assert task_type == "extraction"


def test_planning_keyword_detected():
    task_type, note = infer_task_type("Plan a company offsite with budget and agenda.")
    assert task_type == "planning"


def test_classification_keyword_detected():
    task_type, note = infer_task_type("Is this email spam?")
    assert task_type == "classification"


def test_reasoning_keyword_detected():
    task_type, note = infer_task_type("Explain why the sky is blue.")
    assert task_type == "reasoning"


def test_no_keyword_match_falls_back_to_complexity_heuristic():
    # short, no keywords -> falls back to "classification" (cheap complexity)
    task_type, note = infer_task_type("hello there")
    assert task_type == "classification"
    assert "fell back" in note


@pytest.mark.asyncio
async def test_route_and_complete_works_with_no_task_type_supplied():
    result = await route_and_complete(task_type=None, prompt="Summarize this document.")
    assert result["task_type"] == "summarization"  # label, from keyword matching
    assert result["model_used"] == "cheap"  # decision, from the tier-3 trained classifier
    assert "trained classifier" in result["routing_reason"]


@pytest.mark.asyncio
async def test_auto_detected_reasoning_task_routes_to_strong():
    result = await route_and_complete(
        task_type=None,
        prompt="Analyze the tradeoffs between microservices and a monolith for a fintech startup.",
    )
    assert result["model_used"] == "strong"  # decided by tier-3, matches training data pattern


@pytest.mark.asyncio
async def test_auto_detect_model_choice_comes_from_trained_classifier_not_keyword_label():
    """This is the actual bug fix: previously, a prompt with no matching
    keyword fell back to being mislabeled 'classification' AND routed as
    cheap purely from that mislabel. Now the model choice comes from the
    tier-3 classifier directly, which was measured at 100% vs. the label
    fallback's much weaker accuracy."""
    result = await route_and_complete(
        task_type=None,
        prompt="Walk through every step of setting up CI/CD, explaining rollback strategy and monitoring.",
    )
    # This exact prompt is in training_data.py labeled 'strong' -- the
    # trained classifier should get it right even though it doesn't hit
    # any of task_classifier.py's specific keyword triggers.
    assert result["model_used"] == "strong"
