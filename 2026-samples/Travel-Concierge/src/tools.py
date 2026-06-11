"""
src/tools.py
==============================================================================
Data-backed tool functions for the travel concierge specialist agents.

Each function is decorated with MAF's `@tool` decorator and uses
`Annotated[..., Field(description=...)]` so the framework can auto-generate the
JSON tool schema the model needs for tool calling.

The "backends" here are just the local JSON files in ../data — in a real system
these would be live flight/hotel/car APIs. Keeping them deterministic makes the
agent easy to evaluate and trace.
==============================================================================
"""

from __future__ import annotations

import json
import pathlib
from typing import Annotated

from agent_framework import tool
from pydantic import Field

_DATA_DIR = pathlib.Path(__file__).parent.parent / "data"


def _load(name: str) -> list[dict]:
    with open(_DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


# ──────────────────────────────────────────────────────────────────────────
# FLIGHT TOOLS
# ──────────────────────────────────────────────────────────────────────────
@tool
def search_flights(
    origin: Annotated[str, Field(description="Departure airport IATA code, e.g. 'SEA'")],
    destination: Annotated[str, Field(description="Arrival airport IATA code, e.g. 'NRT'")],
    max_price_usd: Annotated[
        int, Field(description="Maximum acceptable one-way price in USD")
    ] = 100000,
) -> str:
    """Search available flights between two airports under an optional price cap."""
    flights = _load("flights.json")
    matches = [
        f
        for f in flights
        if f["from"].upper() == origin.upper()
        and f["to"].upper() == destination.upper()
        and f["price_usd"] <= max_price_usd
    ]
    matches.sort(key=lambda f: f["price_usd"])
    if not matches:
        return f"No flights found from {origin} to {destination} under ${max_price_usd}."
    return json.dumps(matches, indent=2)


# ──────────────────────────────────────────────────────────────────────────
# HOTEL TOOLS
# ──────────────────────────────────────────────────────────────────────────
@tool
def search_hotels(
    city: Annotated[str, Field(description="Destination city name, e.g. 'Tokyo'")],
    max_nightly_usd: Annotated[
        int, Field(description="Maximum acceptable nightly rate in USD")
    ] = 100000,
    min_stars: Annotated[int, Field(description="Minimum star rating (1-5)")] = 1,
) -> str:
    """Search hotels in a city filtered by nightly price and minimum star rating."""
    hotels = _load("hotels.json")
    matches = [
        h
        for h in hotels
        if h["city"].lower() == city.lower()
        and h["nightly_usd"] <= max_nightly_usd
        and h["stars"] >= min_stars
    ]
    matches.sort(key=lambda h: (-h["rating"], h["nightly_usd"]))
    if not matches:
        return f"No hotels found in {city} matching the criteria."
    return json.dumps(matches, indent=2)


# ──────────────────────────────────────────────────────────────────────────
# CAR RENTAL TOOLS
# ──────────────────────────────────────────────────────────────────────────
@tool
def search_cars(
    city: Annotated[str, Field(description="Pickup city name, e.g. 'Paris'")],
    category: Annotated[
        str,
        Field(
            description="Desired car category: economy, compact, suv, or luxury. "
            "Use 'any' to list all."
        ),
    ] = "any",
) -> str:
    """Search rental cars available in a city, optionally filtered by category."""
    cars = _load("cars.json")
    matches = [
        c
        for c in cars
        if c["city"].lower() == city.lower()
        and (category == "any" or c["category"].lower() == category.lower())
    ]
    matches.sort(key=lambda c: c["daily_usd"])
    if not matches:
        return f"No {category} cars found in {city}."
    return json.dumps(matches, indent=2)
