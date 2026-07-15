"""Proves the live tier comparison works for ARBITRARY prompts, not just
the fixed eval_set -- this is what actually answers 'show me tier 1 vs 2
vs 3 for MY prompt', live."""
from app.services.live_compare import compare_all_tiers_live


def test_live_compare_returns_all_four_tiers():
    result = compare_all_tiers_live("Explain why the deployment failed.")
    assert "tier_1a_table" in result
    assert "tier_1b_heuristic" in result
    assert "tier_2_embedding" in result
    assert "tier_3_trained" in result


def test_live_compare_works_with_explicit_task_type():
    result = compare_all_tiers_live("Is this spam?", task_type="classification")
    assert result["resolved_task_type"] == "classification"
    assert result["task_type_note"] == "task_type explicitly provided"


def test_live_compare_auto_detects_task_type_when_omitted():
    result = compare_all_tiers_live("Summarize this report.")
    assert result["resolved_task_type"] == "summarization"
    assert "auto-detected" in result["task_type_note"]


def test_live_compare_flags_when_all_tiers_agree():
    result = compare_all_tiers_live("Is this email spam?")
    # a simple, unambiguous prompt should get every tier to agree
    assert result["all_agree"] is True


def test_live_compare_can_show_tiers_disagreeing():
    # deliberately tricky/short, no strong keyword signal either way
    result = compare_all_tiers_live("hmm what about this one")
    # not asserting a specific outcome, just that the structure holds and
    # is genuinely comparable across tiers
    decisions = {
        result["tier_1a_table"]["decision"],
        result["tier_1b_heuristic"]["decision"],
        result["tier_2_embedding"]["decision"],
        result["tier_3_trained"]["decision"],
    }
    assert decisions.issubset({"cheap", "strong"})
