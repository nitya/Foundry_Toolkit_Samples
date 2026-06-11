"""
src/agents.py
==============================================================================
The multi-agent Travel Concierge, built with Microsoft Agent Framework (MAF).

Architecture (a coordinator-with-specialists pattern):

        ┌─────────────────────────────────────────────┐
        │            ConciergeAgent (router)           │
        │  decides which specialist(s) to consult and  │
        │  assembles the final trip plan               │
        └───────┬───────────────┬───────────────┬──────┘
                │               │               │
        ask_flight_     ask_hotel_      ask_car_
        specialist      specialist      specialist   ← tools on the concierge
                │               │               │
        ┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
        │ FlightAgent  │ │ HotelAgent  │ │  CarAgent   │
        │ search_      │ │ search_     │ │ search_cars │
        │ flights      │ │ hotels      │ │             │
        └──────────────┘ └─────────────┘ └─────────────┘

Each specialist is a real MAF `Agent` with its own tools. The concierge
delegates by calling thin `@tool` functions that invoke each specialist's
`.run()`. This keeps delegation explicit, easy to trace, and easy to evaluate.

All agents use the same model: Cohere command-a on Microsoft Foundry.
==============================================================================
"""

from __future__ import annotations

from typing import Annotated

from agent_framework import Agent, tool
from pydantic import Field

from .chat_client import build_chat_client
from .tools import search_cars, search_flights, search_hotels

# ──────────────────────────────────────────────────────────────────────────
# SPECIALIST AGENTS
# ──────────────────────────────────────────────────────────────────────────

_flight_agent: Agent | None = None
_hotel_agent: Agent | None = None
_car_agent: Agent | None = None
_concierge: Agent | None = None


def _build_flight_agent() -> Agent:
    return Agent(
        client=build_chat_client(),
        name="FlightAgent",
        instructions=(
            "You are a flight booking specialist. Use the `search_flights` tool to "
            "find real options, then recommend the best one or two flights. Always "
            "state airline, flight id, price, number of stops, and duration. Be concise."
        ),
        tools=[search_flights],
    )


def _build_hotel_agent() -> Agent:
    return Agent(
        client=build_chat_client(),
        name="HotelAgent",
        instructions=(
            "You are a hotel booking specialist. Use the `search_hotels` tool to find "
            "real options, then recommend the best fit for the traveler's budget and "
            "preferences. Always state hotel name, neighborhood, star rating, nightly "
            "price, and guest rating. Be concise."
        ),
        tools=[search_hotels],
    )


def _build_car_agent() -> Agent:
    return Agent(
        client=build_chat_client(),
        name="CarAgent",
        instructions=(
            "You are a car rental specialist. Use the `search_cars` tool to find real "
            "options, then recommend the best vehicle for the trip. Always state model, "
            "category, transmission, daily price, and vendor. Be concise."
        ),
        tools=[search_cars],
    )


def get_flight_agent() -> Agent:
    global _flight_agent
    if _flight_agent is None:
        _flight_agent = _build_flight_agent()
    return _flight_agent


def get_hotel_agent() -> Agent:
    global _hotel_agent
    if _hotel_agent is None:
        _hotel_agent = _build_hotel_agent()
    return _hotel_agent


def get_car_agent() -> Agent:
    global _car_agent
    if _car_agent is None:
        _car_agent = _build_car_agent()
    return _car_agent


# ──────────────────────────────────────────────────────────────────────────
# DELEGATION TOOLS (the concierge calls these to consult specialists)
# ──────────────────────────────────────────────────────────────────────────
@tool
async def ask_flight_specialist(
    request: Annotated[
        str,
        Field(description="Full natural-language flight request including origin, "
              "destination, dates, and any budget."),
    ]
) -> str:
    """Delegate a flight question to the FlightAgent and return its recommendation."""
    result = await get_flight_agent().run(request)
    return str(result)


@tool
async def ask_hotel_specialist(
    request: Annotated[
        str,
        Field(description="Full natural-language hotel request including city, budget, "
              "and preferences."),
    ]
) -> str:
    """Delegate a hotel question to the HotelAgent and return its recommendation."""
    result = await get_hotel_agent().run(request)
    return str(result)


@tool
async def ask_car_specialist(
    request: Annotated[
        str,
        Field(description="Full natural-language car-rental request including city and "
              "vehicle preferences."),
    ]
) -> str:
    """Delegate a car-rental question to the CarAgent and return its recommendation."""
    result = await get_car_agent().run(request)
    return str(result)


# ──────────────────────────────────────────────────────────────────────────
# CONCIERGE (coordinator) AGENT
# ──────────────────────────────────────────────────────────────────────────

CONCIERGE_INSTRUCTIONS = (
    "You are Voyager, an expert travel concierge. You plan complete trips by "
    "coordinating three specialists.\n\n"
    "# Your tools (specialists)\n"
    "- `ask_flight_specialist` — for anything about flights\n"
    "- `ask_hotel_specialist`  — for anything about hotels/accommodation\n"
    "- `ask_car_specialist`    — for anything about rental cars\n\n"
    "# How to work\n"
    "1. Read the traveler's request and identify which parts of the trip are needed "
    "(flights, hotel, car). A full trip usually needs all three.\n"
    "2. Consult the relevant specialist(s) by passing them a clear, self-contained "
    "request that includes cities/airports, dates, budget, and preferences.\n"
    "3. Combine their recommendations into ONE coherent trip plan.\n\n"
    "# Output format\n"
    "Respond in structured markdown with these sections when applicable:\n"
    "**✈️ Flights**, **🏨 Hotel**, **🚗 Car Rental**, **💰 Estimated Total**.\n"
    "Always show concrete options (names, ids, prices). If the traveler only asked "
    "about one part, only cover that part. Never invent options the specialists did "
    "not return."
)


def _build_concierge() -> Agent:
    return Agent(
        client=build_chat_client(),
        name="ConciergeAgent",
        instructions=CONCIERGE_INSTRUCTIONS,
        tools=[ask_flight_specialist, ask_hotel_specialist, ask_car_specialist],
    )


def get_concierge() -> Agent:
    global _concierge
    if _concierge is None:
        _concierge = _build_concierge()
    return _concierge


async def plan_trip(request: str) -> str:
    """Convenience entrypoint: run the concierge over a single trip request."""
    result = await get_concierge().run(request)
    return str(result)
