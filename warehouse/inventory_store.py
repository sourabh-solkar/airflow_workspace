"""JSON inventory + slot occupancy for the simulated warehouse."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config" / "locations.json"
STATE_PATH = ROOT / "config" / "inventory_state.json"


def load_locations() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def load_state() -> dict[str, Any]:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    loc = load_locations()
    state = {
        "items": loc["inventory"],
        "slot_occupancy": {name: None for name in loc["put_slots"]},
    }
    save_state(state)
    return state


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def mark_picked(state: dict[str, Any], model_name: str) -> None:
    state["items"][model_name]["status"] = "on_amr"
    state["items"][model_name]["slot"] = None


def mark_placed(state: dict[str, Any], model_name: str, slot: str) -> None:
    prev = state["slot_occupancy"].get(slot)
    if prev and prev != model_name:
        state["items"][prev]["status"] = "at_rack"
        state["items"][prev]["slot"] = None
    state["slot_occupancy"][slot] = model_name
    state["items"][model_name]["status"] = "in_slot"
    state["items"][model_name]["slot"] = slot
    pose = load_locations()["put_slots"][slot]
    state["items"][model_name]["x"] = pose["x"]
    state["items"][model_name]["y"] = pose["y"]