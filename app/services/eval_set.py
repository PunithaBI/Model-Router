"""
A small, hand-labeled evaluation set: for each prompt, a human (me, building
this project) decided what model SHOULD handle it, based on actually reading
the prompt's content.

This is NOT equivalent to RouteLLM's 80,000+ real human preference
comparisons — it's a tiny, manually-labeled stand-in, built specifically to
make ROUTING_TABLE (task_type-only) and heuristic_router (content-aware)
disagree on some cases, so their accuracy can be measured and compared
rather than assumed.

Several cases are deliberately "tricky": the task_type label suggests one
routing decision, but the actual prompt content suggests the opposite. These
are the cases where a pure task_type lookup (ROUTING_TABLE) is expected to
get it wrong, while a content-aware method has a chance to get it right.
"""

EVAL_SET = [
    # --- Straightforward cases: task_type and content agree ---
    {
        "task_type": "classification",
        "prompt": "Is this email spam?",
        "expected_model": "cheap",
        "note": "straightforward — short, single-step, matches its task_type",
    },
    {
        "task_type": "extraction",
        "prompt": "Extract the date from this text.",
        "expected_model": "cheap",
        "note": "straightforward — short, single-step",
    },
    {
        "task_type": "summarization",
        "prompt": "Summarize this paragraph in one sentence.",
        "expected_model": "cheap",
        "note": "straightforward — short, single-step",
    },
    {
        "task_type": "planning",
        "prompt": "Plan a 5-step database migration with rollback and testing.",
        "expected_model": "strong",
        "note": "straightforward — genuinely multi-step, matches its task_type",
    },
    {
        "task_type": "reasoning",
        "prompt": "Analyze the tradeoffs between microservices and a monolith for a fintech startup, considering compliance, team size, and scaling timeline.",
        "expected_model": "strong",
        "note": "straightforward — long, genuinely complex",
    },

    # --- Tricky cases: task_type label and actual content disagree ---
    {
        "task_type": "classification",
        "prompt": "First determine if this email violates policy, then assess legal risk, then draft an appropriate response citing precedent.",
        "expected_model": "strong",
        "note": "TRICKY — labeled 'classification' but content is genuinely multi-step",
    },
    {
        "task_type": "summarization",
        "prompt": "First read the full report, then identify inconsistencies, then summarize implications for the board, and finally recommend next steps.",
        "expected_model": "strong",
        "note": "TRICKY — labeled 'summarization' but content is genuinely multi-step",
    },
    {
        "task_type": "extraction",
        "prompt": "First identify all named entities, then classify each by type, then cross-reference against the database, finally flag any discrepancies.",
        "expected_model": "strong",
        "note": "TRICKY — labeled 'extraction' but content is genuinely multi-step",
    },
    {
        "task_type": "planning",
        "prompt": "What's next?",
        "expected_model": "cheap",
        "note": "TRICKY — labeled 'planning' but content is trivially short",
    },
    {
        "task_type": "reasoning",
        "prompt": "Explain why the sky is blue.",
        "expected_model": "cheap",
        "note": "TRICKY — labeled 'reasoning' but content is a simple, well-known fact",
    },
]
