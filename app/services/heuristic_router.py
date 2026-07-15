"""
A SECOND, independent routing strategy — a lightweight content heuristic,
as opposed to ROUTING_TABLE's task_type lookup.

This exists specifically to be comparable against the rule table: both take
a prompt and return "cheap" or "strong", so their decisions can be measured
against the same eval set and scored side by side.

Still simplistic (word count + a few keyword signals) — this is NOT a
trained classifier like RouteLLM uses. It's the next rung up from a pure
task_type lookup: it actually looks at prompt CONTENT instead of trusting a
label the caller supplied, which is exactly what ROUTING_TABLE cannot do.
"""

MULTI_STEP_SIGNALS = ["first", "then", "finally", "step", "plan", "afterwards", "next,"]
LONG_PROMPT_WORD_THRESHOLD = 25


def estimate_complexity(prompt: str) -> str:
    """Returns 'cheap' or 'strong' based on surface features of the prompt
    itself, independent of any task_type label."""
    lower = prompt.lower()
    word_count = len(prompt.split())

    has_multi_step_language = any(signal in lower for signal in MULTI_STEP_SIGNALS)
    is_long = word_count > LONG_PROMPT_WORD_THRESHOLD

    if has_multi_step_language or is_long:
        return "strong"
    return "cheap"
