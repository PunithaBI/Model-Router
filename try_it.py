"""
Interactive, one-request-at-a-time explainer.

Unlike demo.py (which runs a fixed set of automated proofs), this script
lets YOU type a task_type and a prompt, sends it to your real running
server, and explains the response field by field in plain language --
exactly like walking through one request by hand, just automated.

Your whole session (every prompt and response) is printed to the screen AND
automatically saved to a timestamped file under results/ when you quit.

Prerequisite: the server must already be running
    (uvicorn app.main:app --reload, or start_server.bat)

Usage:
    python try_it.py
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
    print(" TRY IT -- send your own request and see exactly what happens")
    print("=" * 70)
    print(f"\nValid task types: {', '.join(VALID_TASK_TYPES)}")
    print("(classification/extraction/summarization normally route to 'cheap')")
    print("(planning/reasoning normally route to 'strong')")
    print("\nJust press Enter for task type to let the system AUTO-DETECT it")
    print("from your prompt's content instead of picking one yourself.")
    print("\nTip: include the word 'refuse', 'truncate', 'timeout_cheap', or")
    print("'timeout_strong' in your prompt to see those specific behaviors.")
    print("Type 'quit' at any prompt to exit. Your session will be saved.\n")


def get_task_type() -> str | None:
    """Returns a valid task_type, "" (meaning: auto-detect), or None (quit)."""
    while True:
        try:
            raw = input(f"Task type {VALID_TASK_TYPES} (or press Enter to auto-detect): ").strip().lower()
        except EOFError:
            print("\n  Input stream closed -- exiting.")
            return None
        if raw == "quit":
            return None
        if raw == "":
            return ""  # signal: auto-detect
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


def explain_response(status_code: int, body: dict):
    print("\n" + "-" * 70)
    if status_code != 200:
        error = body.get("error", {})
        print(f"  HTTP status: {status_code} (this call did NOT succeed)")
        print(f"  Error type:  {error.get('type')}")
        print(f"  Message:     {error.get('message')}")
        print(f"  Details:     {error.get('details')}")
        print("-" * 70)
        return

    print(f"  request_id:       {body['request_id']}   (a receipt number for this request)")
    print(f"  task_type:        {body['task_type']}   (auto-detected if you left it blank -- see routing_reason below)")
    print(f"  model_used:       {body['model_used']}   (which employee handled it -- 'cheap' = Junior, 'strong' = Senior)")
    print(f"  fallback_used:    {body['fallback_used']}   (did it have to escalate from cheap to strong?)")
    print(f"  routing_reason:   {body['routing_reason']}")
    print(f"  response_text:    {body['response_text']}")
    print(f"  prompt_tokens:    {body['prompt_tokens']}   (size of what you sent, in billing units)")
    print(f"  completion_tokens:{body['completion_tokens']}   (size of the answer, in billing units)")
    print(f"  cost_usd:         ${body['cost_usd']:.8f}   (real dollar cost of this exact call)")
    print(f"  latency_seconds:  {body['latency_seconds']}s   (how long it actually took)")
    print(f"  finish_reason:    {body['finish_reason']}   ('stop' = complete, 'length' = cut off early)")
    print("-" * 70)

    model_label = "the cheap/fast model (Junior)" if body["model_used"] == "cheap" else "the strong/slow model (Senior)"
    fallback_note = " (this was an ESCALATION after the primary model failed)" if body["fallback_used"] else ""
    print(f"\n  In plain English: your request was routed to {model_label}{fallback_note},")
    print(f"  took {body['latency_seconds']}s, cost ${body['cost_usd']:.8f}, and finished {'completely' if body['finish_reason'] == 'stop' else 'INCOMPLETE -- truncated'}.")


def save_session():
    RESULTS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    output_path = RESULTS_DIR / f"try_it_{timestamp}.txt"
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
                else:
                    print("  (no task_type given -- letting the system auto-detect it)")

                resp = client.post(f"{BASE_URL}/complete", json=payload)
                explain_response(resp.status_code, resp.json())

                print()
    except KeyboardInterrupt:
        pass

    print("\nGoodbye.")
    save_session()


if __name__ == "__main__":
    main()
