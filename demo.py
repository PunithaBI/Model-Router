"""
Automated demo script — proves routing determinism, cost/latency tracking,
fallback behavior, and all three documented failure modes, against your
ALREADY RUNNING server. Zero manual copy-pasting.

Prerequisite: Terminal 1 must be running `uvicorn app.main:app --reload`.

Usage:
    python demo.py

Output is printed to the screen AND automatically saved to a timestamped
file under results/.
"""
import asyncio
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

BASE_URL = "http://localhost:8000"
RESULTS_DIR = Path(__file__).parent / "results"


class Tee:
    def __init__(self, real_stream):
        self.real_stream = real_stream
        self.buffer = []

    def write(self, text):
        self.real_stream.write(text)
        self.buffer.append(text)

    def flush(self):
        self.real_stream.flush()

    def get_contents(self) -> str:
        return "".join(self.buffer)


tee = Tee(sys.stdout)
sys.stdout = tee


def line():
    print("-" * 70)


async def complete(client: httpx.AsyncClient, task_type: str, prompt: str, force_model: str | None = None) -> dict:
    payload = {"task_type": task_type, "prompt": prompt}
    if force_model:
        payload["force_model"] = force_model
    resp = await client.post(f"{BASE_URL}/complete", json=payload)
    return {"status_code": resp.status_code, "body": resp.json()}


async def proof_1_routing_is_deterministic(client: httpx.AsyncClient):
    print("\nPROOF 1: ROUTING IS DETERMINISTIC (easy tasks -> cheap, hard tasks -> strong)")
    line()

    easy = await complete(client, "classification", "Is this ticket urgent or not?")
    hard = await complete(client, "reasoning", "Plan a 3-step database migration with rollback.")

    easy_model = easy["body"]["model_used"]
    hard_model = hard["body"]["model_used"]
    print(f"  classification -> routed to: {easy_model}")
    print(f"  reasoning      -> routed to: {hard_model}")

    # repeat 3 times to prove it's not random
    repeats = [await complete(client, "classification", "Different prompt, same task_type.") for _ in range(3)]
    repeat_models = {r["body"]["model_used"] for r in repeats}
    print(f"  3 repeated classification calls all routed to: {repeat_models}")

    passed = easy_model == "cheap" and hard_model == "strong" and repeat_models == {"cheap"}
    print(f"  Result: {'PASS — routing is deterministic and difficulty-appropriate' if passed else 'FAIL'}")
    return passed


async def proof_2_cost_and_latency_tracked(client: httpx.AsyncClient):
    print("\nPROOF 2: COST AND LATENCY ARE CAPTURED, AND CHEAP IS ACTUALLY CHEAPER + FASTER")
    line()

    prompt = "Summarize this in one line."
    cheap = await complete(client, "classification", prompt, force_model="cheap")
    strong = await complete(client, "classification", prompt, force_model="strong")

    c, s = cheap["body"], strong["body"]
    print(f"  cheap  model -> cost: ${c['cost_usd']:.8f}   latency: {c['latency_seconds']:.2f}s   tokens: {c['prompt_tokens']}in/{c['completion_tokens']}out")
    print(f"  strong model -> cost: ${s['cost_usd']:.8f}   latency: {s['latency_seconds']:.2f}s   tokens: {s['prompt_tokens']}in/{s['completion_tokens']}out")
    print(f"  cost ratio (strong/cheap): {s['cost_usd'] / c['cost_usd']:.1f}x more expensive")

    passed = c["cost_usd"] < s["cost_usd"] and c["latency_seconds"] < s["latency_seconds"]
    print(f"  Result: {'PASS — cheap model is measurably cheaper and faster' if passed else 'FAIL'}")
    return passed


async def proof_3_timeout_triggers_fallback(client: httpx.AsyncClient):
    print("\nPROOF 3: TIMEOUT ON PRIMARY MODEL ESCALATES TO FALLBACK")
    line()

    result = await complete(client, "classification", "this will timeout_cheap the primary model")
    body = result["body"]
    print(f"  Requested task_type='classification' (normally routes to 'cheap')")
    print(f"  Actual model used: {body.get('model_used')}")
    print(f"  Fallback used: {body.get('fallback_used')}")
    print(f"  Routing reason: {body.get('routing_reason')}")

    passed = body.get("model_used") == "strong" and body.get("fallback_used") is True
    print(f"  Result: {'PASS — primary timeout correctly escalated to fallback' if passed else 'FAIL'}")
    return passed


async def proof_4_refusal_fails_closed(client: httpx.AsyncClient):
    print("\nPROOF 4: REFUSAL FAILS CLOSED WITH A CLEAN ERROR (not a crash, not silently ignored)")
    line()

    result = await complete(client, "classification", "please refuse to answer this one")
    print(f"  HTTP status: {result['status_code']}")
    print(f"  Error body: {result['body']}")

    passed = result["status_code"] == 422 and result["body"].get("error", {}).get("type") == "model_refusal"
    print(f"  Result: {'PASS — refusal surfaced as a distinct, structured error' if passed else 'FAIL'}")
    return passed


async def proof_5_truncation_is_flagged(client: httpx.AsyncClient):
    print("\nPROOF 5: TRUNCATION SUCCEEDS BUT IS FLAGGED (dangerous silent-failure case)")
    line()

    result = await complete(client, "classification", "please truncate this response early")
    body = result["body"]
    print(f"  HTTP status: {result['status_code']} (note: this 'succeeds' at the HTTP level)")
    print(f"  finish_reason: {body.get('finish_reason')}")
    print(f"  response_text: {body.get('response_text')}")

    passed = result["status_code"] == 200 and body.get("finish_reason") == "length"
    print(f"  Result: {'PASS — truncation correctly flagged via finish_reason, not hidden' if passed else 'FAIL'}")
    return passed


async def proof_6_stats_report(client: httpx.AsyncClient):
    print("\nPROOF 6: /stats GIVES A REAL COST + LATENCY REPORT ACROSS ALL RUNS SO FAR")
    line()

    resp = await client.get(f"{BASE_URL}/stats")
    body = resp.json()
    print(f"  Total requests logged: {body['total_requests']}")
    print(f"  Total cost so far: ${body['total_cost_usd']:.8f}")
    print(f"  Average latency: {body['avg_latency_seconds']}s")
    print(f"  Fallback rate: {body['fallback_rate'] * 100:.1f}%")
    print(f"  Requests by model: {body['requests_by_model']}")
    print(f"  Cost by model: {body['cost_by_model']}")

    passed = resp.status_code == 200 and body["total_requests"] > 0
    print(f"  Result: {'PASS — aggregate report available and populated' if passed else 'FAIL'}")
    return passed


async def proof_7_routing_method_comparison(client: httpx.AsyncClient):
    print("\nPROOF 7: FOUR ROUTING METHODS, MEASURED HEAD TO HEAD (not assumed)")
    line()
    print("  Tier 1a: ROUTING_TABLE     - task_type label lookup only")
    print("  Tier 1b: heuristic_router  - keyword/length rules on prompt content")
    print("  Tier 2:  embedding_router  - TF-IDF vector similarity to labeled examples")
    print("  Tier 3:  trained_router    - logistic regression trained on labeled examples")
    print("  All scored against the same 10-case held-out eval set.\n")

    resp = await client.get(f"{BASE_URL}/eval/compare")
    body = resp.json()

    print(f"  Tier 1a (table)     accuracy: {body['table_accuracy'] * 100:.0f}%  ({body['table_correct_count']}/{body['total_cases']})")
    print(f"  Tier 1b (heuristic) accuracy: {body['heuristic_accuracy'] * 100:.0f}%  ({body['heuristic_correct_count']}/{body['total_cases']})")
    print(f"  Tier 2  (embedding) accuracy: {body['embedding_accuracy'] * 100:.0f}%  ({body['embedding_correct_count']}/{body['total_cases']})")
    print(f"  Tier 3  (trained)   accuracy: {body['trained_accuracy'] * 100:.0f}%  ({body['trained_correct_count']}/{body['total_cases']})")
    print()
    for case in body["cases"]:
        marks = "".join([
            "T✓" if case["table_correct"] else "T✗",
            " H✓" if case["heuristic_correct"] else " H✗",
            " E✓" if case["embedding_correct"] else " E✗",
            " C✓" if case["trained_correct"] else " C✗",
        ])
        print(f"    [{marks}] {case['note']}")

    passed = resp.status_code == 200 and body["total_cases"] == 10
    print(f"\n  Result: {'PASS — all four methods ran and produced real, measured accuracy numbers' if passed else 'FAIL'}")
    print("  Note: higher tiers scoring better here does NOT mean they're production-ready —")
    print("  the training/reference data is a tiny, hand-labeled set (40 examples, one")
    print("  person's judgment), not real user preference data like RouteLLM's 80,000+")
    print("  human comparisons. This proves the MECHANISM works and is measurable, not")
    print("  that tier 3 should replace tier 1 in production as-is.")
    return passed


async def main():
    print("=" * 70)
    print(" AUTOMATED DEMO: Routing / Cost-Latency / Fallback / Failure Modes")
    print(" Make sure the server is running (uvicorn app.main:app --reload)")
    print("=" * 70)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                await client.get(f"{BASE_URL}/health")
            except httpx.ConnectError:
                print("\nERROR: Could not reach the server at localhost:8000.")
                print("Start it first in another terminal: uvicorn app.main:app --reload")
                return

            results = {
                "Routing determinism": await proof_1_routing_is_deterministic(client),
                "Cost & latency tracked": await proof_2_cost_and_latency_tracked(client),
                "Timeout -> fallback": await proof_3_timeout_triggers_fallback(client),
                "Refusal fails closed": await proof_4_refusal_fails_closed(client),
                "Truncation flagged": await proof_5_truncation_is_flagged(client),
                "Stats report": await proof_6_stats_report(client),
                "Routing method comparison": await proof_7_routing_method_comparison(client),
            }

        print("\n" + "=" * 70)
        print(" SUMMARY")
        line()
        for name, passed in results.items():
            print(f"  {name:<30} {'PASS' if passed else 'FAIL'}")
        print("=" * 70)
    finally:
        RESULTS_DIR.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        output_path = RESULTS_DIR / f"demo_{timestamp}.txt"
        output_path.write_text(tee.get_contents(), encoding="utf-8")
        print(f"\nResults saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
