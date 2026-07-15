"""
Interactive LIVE TIER COMPARISON tool.

Unlike try_it.py (which sends a request and shows ONE final routing
decision), this script lets you type any prompt and see how ALL FOUR
routing tiers would decide it, side by side, for that exact prompt --
using POST /eval/compare-live, not the fixed 10-case eval set.

Your whole session is printed to the screen AND automatically saved to a
timestamped file under results/ when you quit.

Prerequisite: the server must already be running
    (uvicorn app.main:app --reload, or start_server.bat)

Usage:
    python compare_it.py
"""
import sys
from datetime import datetime
from pathlib import Path

import httpx

BASE_URL = "http://localhost:8000"
VALID_TASK_TYPES = ["classification", "extraction", "summarization", "planning", "reasoning"]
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


def print_header():
    print("=" * 70)
    print(" COMPARE IT -- see all 4 routing tiers decide YOUR prompt, live")
    print("=" * 70)
    print("\nFor any prompt you type, this shows what each method decides:")
    print("  Tier 1a (table)     -- task_type label lookup")
    print("  Tier 1b (heuristic) -- keyword/length rules on content")
    print("  Tier 2  (embedding) -- TF-IDF vector similarity to examples")
    print("  Tier 3  (trained)   -- a real trained classifier, with confidence")
    print(f"\nOptional task_type {VALID_TASK_TYPES} -- press Enter to auto-detect it.")
    print("Type 'quit' at any prompt to exit. Your session will be saved.\n")


def get_task_type() -> str | None:
    while True:
        try:
            raw = input(f"Task type {VALID_TASK_TYPES} (or press Enter to auto-detect): ").strip().lower()
        except EOFError:
            print("\n  Input stream closed -- exiting.")
            return None
        if raw == "quit":
            return None
        if raw == "":
            return ""
        if raw in VALID_TASK_TYPES:
            return raw
        print(f"  Not a valid task_type. Choose one of: {', '.join(VALID_TASK_TYPES)}, or press Enter to auto-detect.")


def get_prompt() -> str | None:
    while True:
        try:
            raw = input("Your prompt: ").strip()
        except EOFError:
            print("\n  Input stream closed -- exiting.")
            return None
        if raw.lower() == "quit":
            return None
        if len(raw) == 0:
            print("  Prompt can't be empty -- type something.")
            continue
        return raw


def explain_comparison(body: dict):
    print("\n" + "-" * 70)
    print(f"  Prompt:            {body['prompt']}")
    print(f"  Resolved task_type: {body['resolved_task_type']}   ({body['task_type_note']})")
    print("-" * 70)

    tiers = [
        ("Tier 1a (table)    ", body["tier_1a_table"]),
        ("Tier 1b (heuristic)", body["tier_1b_heuristic"]),
        ("Tier 2  (embedding)", body["tier_2_embedding"]),
        ("Tier 3  (trained)  ", body["tier_3_trained"]),
    ]
    for name, tier in tiers:
        confidence_str = f"  confidence={tier['confidence']}" if tier.get("confidence") is not None else ""
        print(f"  {name} -> {tier['decision']:<7}{confidence_str}")
        print(f"      {tier['note']}")

    print("-" * 70)
    if body["all_agree"]:
        print("  All four tiers AGREE on this prompt.")
    else:
        print("  Tiers DISAGREE on this prompt -- worth looking closer at why.")


def save_session():
    RESULTS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    output_path = RESULTS_DIR / f"compare_it_{timestamp}.txt"
    output_path.write_text(tee.get_contents(), encoding="utf-8")
    print(f"\nSession saved to: {output_path}")


def main():
    print_header()

    try:
        with httpx.Client(timeout=10.0) as client:
            try:
                client.get(f"{BASE_URL}/health")
            except httpx.ConnectError:
                print("ERROR: Could not reach the server at localhost:8000.")
                print("Start it first: uvicorn app.main:app --reload  (or start_server.bat)")
                save_session()
                return

            while True:
                task_type = get_task_type()
                if task_type is None:
                    break
                prompt = get_prompt()
                if prompt is None:
                    break

                payload = {"prompt": prompt}
                if task_type != "":
                    payload["task_type"] = task_type

                resp = client.post(f"{BASE_URL}/eval/compare-live", json=payload)
                if resp.status_code == 200:
                    explain_comparison(resp.json())
                else:
                    print(f"\n  ERROR: HTTP {resp.status_code} -- {resp.text}")

                print()
    except KeyboardInterrupt:
        pass

    print("\nGoodbye.")
    save_session()


if __name__ == "__main__":
    main()
