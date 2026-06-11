"""
eval/run_agent.py — Agent Runner
==============================================================================
Step 1 of local evaluation (per Foundry Toolkit "agent runner" best practice):
replay a test dataset through the REAL agent to collect its actual responses.
The collected responses are written to a JSONL file that the evaluator
(`evaluate.py`) consumes.

Why a separate runner?
  Evaluation should score *real* agent behavior. We run the concierge over each
  query, then capture:
    • query             — the input
    • response          — the final assistant text
    • tool_calls        — which tools the agent invoked (for ToolCallAccuracy)
    • tool_definitions  — the schemas of the tools the agent had available

Usage:
    python -m eval.run_agent                       # uses eval/test_dataset.jsonl
    python -m eval.run_agent --out eval/responses.jsonl
==============================================================================
"""

from __future__ import annotations

import argparse
import asyncio
import json
import pathlib

try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except ImportError:
    pass

from src.agents import get_concierge

_HERE = pathlib.Path(__file__).parent


# Tool schemas the concierge exposes — provided to the ToolCallAccuracyEvaluator
# so it can judge whether the right tool was chosen with the right parameters.
TOOL_DEFINITIONS = [
    {
        "name": "ask_flight_specialist",
        "description": "Delegate a flight question to the FlightAgent.",
        "parameters": {
            "type": "object",
            "properties": {
                "request": {"type": "string", "description": "Full flight request."}
            },
            "required": ["request"],
        },
    },
    {
        "name": "ask_hotel_specialist",
        "description": "Delegate a hotel question to the HotelAgent.",
        "parameters": {
            "type": "object",
            "properties": {
                "request": {"type": "string", "description": "Full hotel request."}
            },
            "required": ["request"],
        },
    },
    {
        "name": "ask_car_specialist",
        "description": "Delegate a car-rental question to the CarAgent.",
        "parameters": {
            "type": "object",
            "properties": {
                "request": {"type": "string", "description": "Full car-rental request."}
            },
            "required": ["request"],
        },
    },
]


def _extract_tool_calls(messages: list[dict]) -> list[dict]:
    """Pull tool calls out of the MAF conversation history (to_dict form)."""
    tool_calls: list[dict] = []
    for msg in messages:
        for content in msg.get("contents", []) or []:
            # MAF function-call content carries name + arguments.
            if content.get("type") in ("function_call", "tool_call") or "name" in content:
                name = content.get("name")
                if not name:
                    continue
                tool_calls.append(
                    {
                        "type": "tool_call",
                        "name": name,
                        "arguments": content.get("arguments", {}),
                    }
                )
    return tool_calls


async def _run(dataset: pathlib.Path, out: pathlib.Path) -> None:
    concierge = get_concierge()
    rows: list[dict] = []

    with open(dataset, encoding="utf-8") as f:
        cases = [json.loads(line) for line in f if line.strip()]

    print(f"Running {len(cases)} cases through ConciergeAgent...\n")
    for i, case in enumerate(cases, 1):
        query = case["query"]
        print(f"[{i}/{len(cases)}] {query[:70]}...")

        result = await concierge.run(query)
        # Best-practice MAF response capture:
        messages = [m.to_dict() for m in result.messages]
        final_output = result.messages[-1].text

        rows.append(
            {
                "query": query,
                "response": final_output,
                "tool_calls": _extract_tool_calls(messages),
                "tool_definitions": TOOL_DEFINITIONS,
                "expected_topics": case.get("expected_topics", []),
            }
        )

    with open(out, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")

    print(f"\n✅ Wrote {len(rows)} responses to {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay dataset through the agent")
    parser.add_argument("--dataset", default=str(_HERE / "test_dataset.jsonl"))
    parser.add_argument("--out", default=str(_HERE / "responses.jsonl"))
    args = parser.parse_args()
    asyncio.run(_run(pathlib.Path(args.dataset), pathlib.Path(args.out)))


if __name__ == "__main__":
    main()
