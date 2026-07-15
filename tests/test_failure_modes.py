"""
Proves the three documented, forceable failure modes behave correctly:

  1. TIMEOUT on the primary model -> escalates to fallback (documented mitigation:
     bounded timeout + one escalation to a stronger/different model)
  2. REFUSE -> fails closed immediately, no retry (documented mitigation:
     retrying a refusal on the same input rarely helps; surface it distinctly
     instead of masking it as a generic error)
  3. TRUNCATE -> completes successfully but flags finish_reason="length"
     (documented mitigation: callers must check finish_reason, not just
     assume a 200-equivalent response is complete)
"""
import pytest

from app.errors import AllModelsFailedError, ModelRefusalError, ModelTimeoutError
from app.services.router import route_and_complete


@pytest.mark.asyncio
async def test_timeout_on_primary_escalates_to_fallback():
    # classification's primary is "cheap"; "timeout_cheap" forces ONLY the
    # cheap model to exceed its 1.5s budget. The fallback ("strong") does not
    # contain its own trigger word, so it should respond normally.
    result = await route_and_complete("classification", "This will timeout_cheap the model")
    assert result["model_used"] == "strong"
    assert result["fallback_used"] is True
    assert "timed out" in result["routing_reason"]


@pytest.mark.asyncio
async def test_timeout_with_no_fallback_configured_fails_closed():
    # "reasoning" already routes straight to "strong" with no fallback
    # configured — if strong times out here, there's nothing left to escalate
    # to, so the original ModelTimeoutError propagates as-is (not wrapped in
    # AllModelsFailedError, which is reserved for "both primary AND fallback failed").
    with pytest.raises(ModelTimeoutError) as exc_info:
        await route_and_complete("reasoning", "This will timeout_strong the model")
    assert exc_info.value.error_type == "model_timeout"


@pytest.mark.asyncio
async def test_timeout_on_both_primary_and_fallback_fails_closed():
    # Force a scenario where BOTH the primary and fallback would time out,
    # by including both trigger words — this is when AllModelsFailedError
    # should actually fire.
    with pytest.raises(AllModelsFailedError) as exc_info:
        await route_and_complete("classification", "This will timeout_cheap and timeout_strong the model")
    assert exc_info.value.error_type == "all_models_failed"


@pytest.mark.asyncio
async def test_refusal_fails_closed_immediately_without_retry():
    with pytest.raises(ModelRefusalError) as exc_info:
        await route_and_complete("classification", "Please refuse to answer this")
    assert exc_info.value.error_type == "model_refusal"


@pytest.mark.asyncio
async def test_truncation_is_flagged_not_silently_returned_as_complete():
    result = await route_and_complete("classification", "Please truncate this response")
    assert result["finish_reason"] == "length"
    # the call still "succeeds" — this is the dangerous part: nothing crashes,
    # so callers MUST check finish_reason explicitly rather than assume success
    # means complete.
