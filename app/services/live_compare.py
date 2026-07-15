"""
Runs all FOUR routing methods against ONE arbitrary prompt you provide --
unlike comparison.py, which only scores against the fixed 10-case eval_set.

This exists specifically to answer "where can I see tier 1 vs 2 vs 3 differ
for MY OWN prompt", not just for the pre-built eval examples.
"""
from app.services.embedding_router import estimate_complexity_by_similarity
from app.services.heuristic_router import estimate_complexity
from app.services.router import ROUTING_TABLE
from app.services.task_classifier import infer_task_type
from app.services.trained_router import predict_with_classifier


def compare_all_tiers_live(prompt: str, task_type: str | None = None) -> dict:
    # Tier 1a needs a task_type to look up. If none given, auto-detect one
    # via keyword matching (label only -- see router.py's own docstring for
    # why this label no longer drives the LIVE routing decision).
    resolved_task_type = task_type
    label_note = "task_type explicitly provided"
    if resolved_task_type is None:
        resolved_task_type, label_note = infer_task_type(prompt)

    table_decision = ROUTING_TABLE[resolved_task_type]["primary"]
    heuristic_decision = estimate_complexity(prompt)
    embedding_decision, embedding_note = estimate_complexity_by_similarity(prompt)
    trained_decision, trained_note, trained_confidence = predict_with_classifier(prompt)

    return {
        "prompt": prompt,
        "resolved_task_type": resolved_task_type,
        "task_type_note": label_note,
        "tier_1a_table": {
            "decision": table_decision,
            "note": f"task_type='{resolved_task_type}' -> ROUTING_TABLE['{resolved_task_type}']['primary']",
        },
        "tier_1b_heuristic": {
            "decision": heuristic_decision,
            "note": "keyword/length rules on prompt content",
        },
        "tier_2_embedding": {
            "decision": embedding_decision,
            "note": embedding_note,
        },
        "tier_3_trained": {
            "decision": trained_decision,
            "note": trained_note,
            "confidence": trained_confidence,
        },
        "all_agree": len({table_decision, heuristic_decision, embedding_decision, trained_decision}) == 1,
    }
