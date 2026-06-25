from __future__ import annotations

from copy import deepcopy
from typing import Any


ZERODHA_LIMITS: dict[str, Any] = {
    "broker": "zerodha",
    "websocket": {
        "max_instruments_per_connection": 3000,
        "max_connections_per_api_key": 3,
        "artha_recorder_enforced_symbol_cap": 3000,
    },
    "orders": {
        "max_orders_per_second": 10,
        "max_orders_per_minute": 400,
        "max_orders_per_day": 5000,
        "max_modifications_per_order": 25,
    },
    "policy": {
        "training": "soft_penalty",
        "paper": "report_only",
        "live": "hard_blocked_in_v1",
    },
}


def broker_limits_for(broker: str | None = "zerodha") -> dict[str, Any]:
    normalized = (broker or "zerodha").lower()
    limits = deepcopy(ZERODHA_LIMITS)
    if normalized != "zerodha":
        limits["broker"] = normalized
        limits["unsupported"] = True
    return limits

