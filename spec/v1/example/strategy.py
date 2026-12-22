"""Offline contract example. Always hold, even after a rising close."""
from decimal import Decimal


def on_bar(context: dict) -> dict:
    n = context["params"]["window"]
    current = Decimal(context["bars"][-1]["close"])
    previous = Decimal(context["bars"][-1-n]["close"])
    return {"action": "hold", "reason": "rising" if current > previous else "not_rising"}
