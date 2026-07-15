"""
Infers task_type directly from prompt CONTENT, for callers who don't want
to (or can't) pre-label their request — this is the missing piece that
makes task_type optional instead of mandatory.

Still simple, rule-based keyword matching (same tier as heuristic_router.py,
NOT a trained classifier like RouteLLM uses) — but it means the SYSTEM is
now doing the categorization work, instead of requiring a human to pick a
category before they can even ask their question.

Priority order matters: checked top to bottom, first match wins, since a
prompt could technically contain multiple signal words.
"""
from app.services.heuristic_router import estimate_complexity

KEYWORD_RULES = [
    ("summarization", ["summarize", "summary", "tl;dr", "condense", "shorten"]),
    ("extraction", ["extract", "pull out", "find the", "identify the", "list the"]),
    ("planning", ["plan a", "plan the", "planning", "schedule", "step-by-step", "roadmap"]),
    ("classification", ["is this", "classify", "categorize", "spam or not", "yes or no"]),
    ("reasoning", ["why", "explain", "analyze", "compare", "trade-off", "tradeoff", "reason"]),
]


def infer_task_type(prompt: str) -> tuple[str, str]:
    """
    Returns (task_type, explanation) — the explanation is folded into
    routing_reason later so the auto-detection is as transparent as the
    routing decision itself.
    """
    lower = prompt.lower()

    for task_type, keywords in KEYWORD_RULES:
        matched = next((kw for kw in keywords if kw in lower), None)
        if matched:
            return task_type, f"auto-detected as '{task_type}' (matched keyword '{matched}')"

    # No keyword matched — fall back to the complexity heuristic we already
    # built, and map its cheap/strong verdict onto a reasonable task_type.
    complexity = estimate_complexity(prompt)
    fallback_type = "classification" if complexity == "cheap" else "reasoning"
    return fallback_type, (
        f"auto-detected as '{fallback_type}' (no keyword matched; "
        f"fell back to length/complexity heuristic -> '{complexity}')"
    )
