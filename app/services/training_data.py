"""
A larger hand-labeled dataset (40 examples), separate from eval_set.py.

IMPORTANT HONEST LIMITATION: these labels are one person's (mine, building
this project) judgment calls, not real human preference data collected from
actual model outputs — unlike RouteLLM's 80,000+ real comparisons. This is
a toy-scale, demonstration-purpose dataset. It's genuinely useful for
showing HOW tier 2 (similarity) and tier 3 (trained classifier) mechanically
work, and for measuring them against eval_set.py's held-out test cases — but
the absolute accuracy numbers should not be read as "this is production-ready
routing," only as "this is a working demonstration of the mechanism."

eval_set.py is kept completely separate and is NEVER used for training —
it exists purely as a held-out test set, so accuracy scores on it are a fair
comparison, not the classifier just memorizing its own training data.
"""

TRAINING_DATA = [
    # classification (cheap) — 8 examples
    {"prompt": "Is this email spam?", "label": "cheap"},
    {"prompt": "Categorize this ticket as billing, technical, or general.", "label": "cheap"},
    {"prompt": "Is this review positive or negative?", "label": "cheap"},
    {"prompt": "Tag this message as urgent or not urgent.", "label": "cheap"},
    {"prompt": "Is this comment appropriate for our forum?", "label": "cheap"},
    {"prompt": "Classify this image description as indoor or outdoor.", "label": "cheap"},
    {"prompt": "Does this text contain profanity, yes or no?", "label": "cheap"},
    {"prompt": "Is this a question or a statement?", "label": "cheap"},

    # extraction (cheap) — 6 examples
    {"prompt": "Extract the phone number from this text.", "label": "cheap"},
    {"prompt": "Pull out the shipping address from this order.", "label": "cheap"},
    {"prompt": "Find the total amount due in this invoice.", "label": "cheap"},
    {"prompt": "Identify the sender's email address.", "label": "cheap"},
    {"prompt": "List the product names mentioned in this text.", "label": "cheap"},
    {"prompt": "Extract the meeting date and time.", "label": "cheap"},

    # summarization (cheap) — 6 examples
    {"prompt": "Summarize this paragraph in one sentence.", "label": "cheap"},
    {"prompt": "Give me a one-line summary of this email.", "label": "cheap"},
    {"prompt": "Condense this article into a short summary.", "label": "cheap"},
    {"prompt": "TL;DR this support ticket for me.", "label": "cheap"},
    {"prompt": "Shorten this description to two sentences.", "label": "cheap"},
    {"prompt": "Summarize the key point of this message.", "label": "cheap"},

    # planning (strong) — 6 examples
    {"prompt": "Plan a 5-step database migration with rollback and testing.", "label": "strong"},
    {"prompt": "Create a project roadmap for launching a new mobile app.", "label": "strong"},
    {"prompt": "Plan a company offsite with budget, venue, and agenda.", "label": "strong"},
    {"prompt": "Outline a step-by-step onboarding process for new hires.", "label": "strong"},
    {"prompt": "Design a rollout plan for migrating to a new payment provider.", "label": "strong"},
    {"prompt": "Build a schedule for a 3-month product launch with milestones.", "label": "strong"},

    # reasoning (strong) — 8 examples
    {"prompt": "Analyze the tradeoffs between microservices and a monolith for a fintech startup.", "label": "strong"},
    {"prompt": "Explain why interest rate changes affect currency exchange rates.", "label": "strong"},
    {"prompt": "Compare the pros and cons of remote work versus office work for a growing team.", "label": "strong"},
    {"prompt": "Why did the project timeline slip, considering all the dependencies involved?", "label": "strong"},
    {"prompt": "Reason through the legal and financial implications of this contract clause.", "label": "strong"},
    {"prompt": "Analyze the root cause of the production outage across the whole system.", "label": "strong"},
    {"prompt": "Explain the tradeoff between consistency and availability in distributed systems.", "label": "strong"},
    {"prompt": "Why would a startup choose a monorepo over multiple repositories?", "label": "strong"},

    # tricky / mismatched-style examples, deliberately included so the
    # classifier learns complexity signals rather than just task-type words
    {"prompt": "First determine if this violates policy, then assess risk, then draft a response.", "label": "strong"},
    {"prompt": "What's next?", "label": "cheap"},
    {"prompt": "hello there", "label": "cheap"},
    {"prompt": "First read the report, then identify inconsistencies, then summarize implications, finally recommend next steps.", "label": "strong"},
    {"prompt": "quick check please", "label": "cheap"},
    {"prompt": "Walk through every step of setting up CI/CD, explaining rollback strategy, canary releases, and monitoring at each stage.", "label": "strong"},
]
