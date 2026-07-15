"""
Proves the routing-method comparison runs all FOUR methods and reports
real, measured accuracy -- this is the concrete answer to 'what justifies
this routing method,' across the full tier spectrum (rule table, content
heuristic, TF-IDF similarity, trained classifier).
"""
from app.services.comparison import run_comparison


def test_comparison_runs_against_full_eval_set():
    result = run_comparison()
    assert result["total_cases"] == 10
    assert len(result["cases"]) == 10


def test_all_four_methods_produce_accuracy_scores_between_0_and_1():
    result = run_comparison()
    for key in ("table_accuracy", "heuristic_accuracy", "embedding_accuracy", "trained_accuracy"):
        assert 0.0 <= result[key] <= 1.0


def test_table_method_struggles_specifically_on_tricky_mismatched_cases():
    """The rule table trusts task_type blindly, so it should get every
    'TRICKY' case wrong -- that's the entire point of including them."""
    result = run_comparison()
    tricky_cases = [c for c in result["cases"] if "TRICKY" in c["note"]]
    assert len(tricky_cases) == 5

    table_correct_on_tricky = sum(1 for c in tricky_cases if c["table_correct"])
    assert table_correct_on_tricky == 0, (
        "the task_type-only table should not be able to get tricky "
        "content-mismatched cases right, by construction"
    )


def test_content_aware_methods_do_better_than_table_on_tricky_cases():
    """Every content-aware method (heuristic, embedding, trained) should
    catch at least some of the tricky cases the table structurally cannot."""
    result = run_comparison()
    tricky_cases = [c for c in result["cases"] if "TRICKY" in c["note"]]

    for method in ("heuristic", "embedding", "trained"):
        correct_on_tricky = sum(1 for c in tricky_cases if c[f"{method}_correct"])
        assert correct_on_tricky > 0, (
            f"{method} should outperform the label-only table on at least "
            f"some content/label mismatches"
        )


def test_trained_classifier_reports_a_confidence_score():
    result = run_comparison()
    for case in result["cases"]:
        assert 0.0 <= case["trained_confidence"] <= 1.0


def test_print_full_comparison_report(capsys):
    """Not a strict assertion test -- prints the full report so it's
    visible in test output/CI logs, same purpose as demo.py's printed proofs."""
    result = run_comparison()
    print(f"\nTable accuracy:     {result['table_accuracy'] * 100:.0f}% ({result['table_correct_count']}/{result['total_cases']})")
    print(f"Heuristic accuracy: {result['heuristic_accuracy'] * 100:.0f}% ({result['heuristic_correct_count']}/{result['total_cases']})")
    print(f"Embedding accuracy: {result['embedding_accuracy'] * 100:.0f}% ({result['embedding_correct_count']}/{result['total_cases']})")
    print(f"Trained accuracy:   {result['trained_accuracy'] * 100:.0f}% ({result['trained_correct_count']}/{result['total_cases']})")
    for case in result["cases"]:
        marks = "".join([
            "T✓" if case["table_correct"] else "T✗",
            " H✓" if case["heuristic_correct"] else " H✗",
            " E✓" if case["embedding_correct"] else " E✗",
            " C✓" if case["trained_correct"] else " C✗",
        ])
        print(f"  [{marks}] {case['note']}")
