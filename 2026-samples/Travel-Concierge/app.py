"""
app.py — Travel Concierge entrypoint
==============================================================================
Following the latest Microsoft Agent Framework hosted-agent guidance:

  • The DEFAULT entrypoint (no flags) starts an HTTP server via the Foundry
    hosting adapter (`agent-framework-foundry-hosting` → `ResponsesHostServer`).
    The SAME code path is used for local debugging (Agent Inspector) AND for
    the deployed Foundry hosted agent. The adapter listens on port 8088 and
    speaks the OpenAI-compatible `/responses` protocol.

  • `--cli` runs an interactive terminal chat — handy during the workshop.

Run modes
---------
  Default / hosted (no flags) — HTTP server on :8088, used by Foundry & Inspector:
      python app.py
      # debug + inspector:  agentdev run app.py --port 8088
      # then open the inspector:  command `ai-mlstudio.openTestTool`

  CLI mode (interactive chat in the terminal):
      python app.py --cli

Environment
-----------
`load_dotenv(override=False)` ensures Foundry-injected runtime variables take
precedence over local .env values when the agent is deployed.
==============================================================================
"""

from __future__ import annotations

import argparse
import asyncio
import logging

# Load .env if present, but NEVER override variables the Foundry platform injects.
try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except ImportError:
    pass

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

# Set up tracing BEFORE building agents so MAF instrumentation hooks in early.
from src.observability import setup_tracing  # noqa: E402

setup_tracing()

from src.agents import (  # noqa: E402
    get_car_agent,
    get_concierge,
    get_flight_agent,
    get_hotel_agent,
    plan_trip,
)

# Module-level handles discoverable by the agentdev host / Agent Inspector.
concierge = get_concierge()
flight_agent = get_flight_agent()
hotel_agent = get_hotel_agent()
car_agent = get_car_agent()

logger = logging.getLogger("travel-concierge")


async def _cli_loop() -> None:
    print("\n🌍 Voyager Travel Concierge (Cohere command-a on Foundry)")
    print("Type a trip request, or 'quit' to exit.\n")
    print("Example: 'Plan a 5-night Tokyo trip from Seattle around 2026-07-12, "
          "mid-range hotel, and a compact rental car.'\n")
    while True:
        try:
            query = input("you > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if query.lower() in ("quit", "exit", "q"):
            break
        if not query:
            continue
        answer = await plan_trip(query)
        print(f"\nVoyager >\n{answer}\n")


def _run_http_server() -> None:
    """Default entrypoint: wrap the concierge with the Foundry hosting adapter.

    The adapter exposes the OpenAI-compatible `/responses` endpoint on :8088.
    This is the same server Foundry runs in production, and the one the
    Foundry Toolkit Agent Inspector connects to during local debugging.
    """
    from agent_framework_foundry_hosting import ResponsesHostServer

    logger.info("Starting Travel Concierge HTTP server (hosting adapter) on :8088")
    ResponsesHostServer(concierge).run()


def main() -> None:
    parser = argparse.ArgumentParser(description="Travel Concierge")
    parser.add_argument("--cli", action="store_true", help="Interactive terminal chat")
    args = parser.parse_args()

    if args.cli:
        asyncio.run(_cli_loop())
    else:
        # Default (no flags) = HTTP server via the hosting adapter.
        _run_http_server()


if __name__ == "__main__":
    main()
