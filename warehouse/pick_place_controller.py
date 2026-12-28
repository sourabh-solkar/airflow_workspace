"""
AMR pick & place controller for Gazebo Classic warehouse_world.

Flow: navigate to pallet -> lift fork -> attach (pose sync) -> navigate to put_slot -> place.
"""

from __future__ import annotations

import argparse
import math
import time

from gazebo_bridge import GazeboBridge, Pose
from inventory_store import (
    load_locations,
    load_state,
    mark_picked,
    mark_placed,
    save_state,
)
from slot_optimizer import choose_put_slot, score_layout


class PickPlaceController:
    def __init__(self, dry_run: bool = False) -> None:
        self.loc = load_locations()
        self.state = load_state()
        self.bridge = GazeboBridge(world=self.loc["world"], dry_run=dry_run)
        self.robot = self.loc["robot_model"]
        self.fork_offset = float(self.loc["fork_offset_m"])
        self.carry_z = float(self.loc["carry_height_m"])
        self._carrying: str | None = None

    def _approach_pose(self, x: float, y: float, yaw: float | None = None) -> Pose:
        if yaw is None:
            rx = self.loc["robot_spawn"]["x"]
            ry = self.loc["robot_spawn"]["y"]
            yaw = math.atan2(y - ry, x - rx)
        standoff = 0.9
        tx = x - standoff * math.cos(yaw)
        ty = y - standoff * math.sin(yaw)
        return Pose(tx, ty, 0.12, yaw)

    def _sync_payload_on_fork(self, payload: str) -> None:
        tip = self.bridge.fork_on_fork_tip(self.robot, self.fork_offset, self.carry_z)
        self.bridge.set_pose(payload, tip)

    def pick(self, payload_model: str) -> None:
        item = self.state["items"][payload_model]
        x, y = float(item["x"]), float(item["y"])
        print(f"PICK {payload_model} ({item['sku']}) at ({x:.2f}, {y:.2f})")

        target = self._approach_pose(x, y)
        self.bridge.move_base_linear(self.robot, target, steps=35, pause_s=0.04)

        self.bridge.set_joint_position(self.robot, "fork_lift", 0.0)
        time.sleep(0.2)
        self.bridge.set_joint_position(self.robot, "fork_lift", 0.25)
        time.sleep(0.2)

        self._sync_payload_on_fork(payload_model)
        self._carrying = payload_model
        mark_picked(self.state, payload_model)
        save_state(self.state)

    def place(self, slot_name: str) -> None:
        if not self._carrying:
            raise RuntimeError("Nothing on fork — call pick() first")

        slot = self.loc["put_slots"][slot_name]
        px, py = float(slot["x"]), float(slot["y"])
        pyaw = float(slot.get("yaw", 0))
        payload = self._carrying
        print(f"PLACE {payload} -> {slot_name} at ({px:.2f}, {py:.2f})")

        target = self._approach_pose(px, py, pyaw)
        self.bridge.move_base_linear(self.robot, target, steps=35, pause_s=0.04)
        self._sync_payload_on_fork(payload)

        self.bridge.set_joint_position(self.robot, "fork_lift", 0.05)
        time.sleep(0.15)
        self.bridge.set_pose(payload, Pose(px, py, float(slot["z"]), pyaw))
        self.bridge.set_joint_position(self.robot, "fork_lift", 0.25)

        mark_placed(self.state, payload, slot_name)
        self._carrying = None
        save_state(self.state)

    def run_mission(self, payload_model: str, slot_name: str | None = None) -> str:
        sku = self.state["items"][payload_model]["sku"]
        slot = slot_name or choose_put_slot(self.state, sku, self.loc)
        print(f"Mission: {payload_model} ({sku}) -> {slot}")
        self.bridge.ensure_connected(self.robot)
        self.pick(payload_model)
        # Keep payload glued to fork while driving
        steps = 35
        slot_pose = self.loc["put_slots"][slot]
        target = self._approach_pose(float(slot_pose["x"]), float(slot_pose["y"]))
        for t in range(1, steps + 1):
            alpha = t / steps
            cur = self.bridge.get_pose(self.robot) or target
            x = cur.x + (target.x - cur.x) * alpha
            y = cur.y + (target.y - cur.y) * alpha
            yaw = cur.yaw + (target.yaw - cur.yaw) * alpha
            self.bridge.set_pose(self.robot, Pose(x, y, 0.12, yaw))
            self._sync_payload_on_fork(payload_model)
            time.sleep(0.04)

        self._carrying = payload_model
        self.place(slot)
        layout = score_layout(self.state)
        print(f"Mission complete. Layout utilization score: {layout:.2f}")
        return slot


def missions_pending_at_rack(state: dict) -> list[str]:
    return [
        name
        for name, item in state["items"].items()
        if item.get("status") == "at_rack"
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Automatic pick (rack) -> place (put_slot) in Gazebo",
        epilog="Example: python3 pick_place_controller.py --payload inv_0",
    )
    parser.add_argument("--payload", default="inv_0", help="Gazebo box model, e.g. inv_0")
    parser.add_argument(
        "--slot",
        default=None,
        help="Force destination: put_slot_a | put_slot_b | put_slot_c",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run missions for every box still at_rack (one after another)",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    ctrl = PickPlaceController(dry_run=args.dry_run)
    targets = missions_pending_at_rack(ctrl.state) if args.all else [args.payload]

    for model in targets:
        if model not in ctrl.state["items"]:
            print(f"Skip unknown model: {model}")
            continue
        if ctrl.state["items"][model].get("status") != "at_rack" and not args.all:
            print(f"Note: {model} status={ctrl.state['items'][model].get('status')}")
        slot = ctrl.run_mission(model, slot_name=args.slot)
        print(f"Done: {model} -> {slot}")
        ctrl.state = load_state()


if __name__ == "__main__":
    main()