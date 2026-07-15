"""
Compares FOUR independent routing methods against the same hand-labeled,
held-out eval set (eval_set.py -- never used for training, kept completely
separate from training_data.py):

  Tier 1a: ROUTING_TABLE     -- task_type label lookup only
  Tier 1b: heuristic_router  -- keyword/length rules on prompt content
  Tier 2:  embedding_router  -- TF-IDF vector similarity to labeled examples
  Tier 3:  trained_router    -- logistic regression trained on labeled examples

This is the measured answer to "which routing method is actually best,"
across the full spectrum discussed conceptually, all runnable and testable
in one place.
"""
from app.services.embedding_router import estimate_complexity_by_similarity
from app.services.eval_set import EVAL_SET
from app.services.heuristic_router import estimate_complexity
from app.services.router import ROUTING_TABLE
from app.services.trained_router import predict_with_classifier


def run_comparison() -> dict:
    case_results = []
    correct_counts = {"table": 0, "heuristic": 0, "embedding": 0, "trained": 0}

    for case in EVAL_SET:
        expected = case["expected_model"]
        prompt = case["prompt"]

        table_decision = ROUTING_TABLE[case["task_type"]]["primary"]
        heuristic_decision = estimate_complexity(prompt)
        embedding_decision, embedding_note = estimate_complexity_by_similarity(prompt)
        trained_decision, trained_note, trained_confidence = predict_with_classifier(prompt)

        decisions = {
            "table": table_decision,
            "heuristic": heuristic_decision,
            "embedding": embedding_decision,
            "trained": trained_decision,
        }
        for method, decision in decisions.items():
            if decision == expected:
                correct_counts[method] += 1

        case_results.append({
            "task_type": case["task_type"],
            "prompt": prompt,
            "note": case["note"],
            "expected_model": expected,
            "table_decision": table_decision,
            "table_correct": table_decision == expected,
            "heuristic_decision": heuristic_decision,
            "heuristic_correct": heuristic_decision == expected,
            "embedding_decision": embedding_decision,
            "embedding_correct": embedding_decision == expected,
            "embedding_note": embedding_note,
            "trained_decision": trained_decision,
            "trained_correct": trained_decision == expected,
            "trained_confidence": trained_confidence,
            "trained_note": trained_note,
        })

    total = len(EVAL_SET)
    return {
        "total_cases": total,
        "table_accuracy": round(correct_counts["table"] / total, 3),
        "heuristic_accuracy": round(correct_counts["heuristic"] / total, 3),
        "embedding_accuracy": round(correct_counts["embedding"] / total, 3),
        "trained_accuracy": round(correct_counts["trained"] / total, 3),
        "table_correct_count": correct_counts["table"],
        "heuristic_correct_count": correct_counts["heuristic"],
        "embedding_correct_count": correct_counts["embedding"],
        "trained_correct_count": correct_counts["trained"],
        "cases": case_results,
    }
