"""
Slot assignment — placeholder for future AI / optimization.

Today: simple rules (empty slot, SKU affinity). Later: RL, MILP, or LLM policy.
"""

from __future__ import annotations

from typing import Any


def choose_put_slot(state: dict[str, Any], sku: str, locations: dict[str, Any]) -> str:
    """
    Pick a dedicated put slot for a payload.

    Heuristic (v1):
    - Prefer empty slot.
    - SKU-A -> put_slot_a, SKU-B -> put_slot_b, SKU-C -> put_slot_c if free.
    - Else first free slot.
    """
    occupancy = state["slot_occupancy"]
    preference = {
        "SKU-A": "put_slot_a",
        "SKU-B": "put_slot_b",
        "SKU-C": "put_slot_c",
    }
    preferred = preference.get(sku)
    if preferred and occupancy.get(preferred) is None:
        return preferred

    for name in locations["put_slots"]:
        if occupancy.get(name) is None:
            return name

    raise RuntimeError("No free put slots — run optimization / expand storage (future AI).")


def score_layout(state: dict[str, Any]) -> float:
    """Higher is better. Future: travel time, aisle congestion, pick path length."""
    filled = sum(1 for v in state["slot_occupancy"].values() if v)
    total = len(state["slot_occupancy"])
    return filled / max(total, 1)