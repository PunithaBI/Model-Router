"""
Token economics: estimate and calculate real cost per call.

Prices are USD per 1 million tokens, loosely modeled on the real gap between
a lightweight and a frontier-tier model (roughly a 10-12x price difference),
so the cost comparison in demos/tests is realistic in shape, not just in
having "two different numbers."
"""
from app.clients import mock_cheap_model, mock_strong_model

PRICING = {
    "cheap": {
        "input": mock_cheap_model.PRICE_PER_MILLION_INPUT,
        "output": mock_cheap_model.PRICE_PER_MILLION_OUTPUT,
    },
    "strong": {
        "input": mock_strong_model.PRICE_PER_MILLION_INPUT,
        "output": mock_strong_model.PRICE_PER_MILLION_OUTPUT,
    },
}


def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = PRICING[model]
    input_cost = (prompt_tokens / 1_000_000) * rates["input"]
    output_cost = (completion_tokens / 1_000_000) * rates["output"]
    return round(input_cost + output_cost, 8)
