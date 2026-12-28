"""Control Gazebo Classic models via the ``gz`` CLI (pose + fork joint)."""

from __future__ import annotations

import math
import re
import subprocess
import time
from dataclasses import dataclass
from typing import Iterable


@dataclass
class Pose:
    x: float
    y: float
    z: float
    yaw: float = 0.0


class GazeboBridge:
    def __init__(self, world: str = "warehouse_world", dry_run: bool = False) -> None:
        self.world = world
        self.dry_run = dry_run

    def _run(self, args: Iterable[str], check: bool = True) -> subprocess.CompletedProcess[str]:
        cmd = list(args)
        if self.dry_run:
            print("[dry-run]", " ".join(cmd))
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if check and proc.returncode != 0:
            msg = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"Gazebo command failed ({proc.returncode}): {' '.join(cmd)}\n{msg}\n"
                "Start Gazebo first: cd ~/airflow_workspace && gazebo sdf/warehouse_world.sdf"
            )
        return proc

    def ensure_connected(self, model: str = "warehouse_amr") -> Pose:
        pose = self.get_pose(model)
        if pose is None:
            raise RuntimeError(
                f"Cannot read model '{model}' in world '{self.world}'.\n"
                "1) Run: gazebo sdf/warehouse_world.sdf  (leave it open)\n"
                "2) Click Play in the GUI\n"
                "3) Retry teleop / pick-place in another terminal"
            )
        return pose

    def set_pose(self, model: str, pose: Pose) -> None:
        """Set model pose (teleport). Z should stay ~0.12 for warehouse_amr."""
        self._run(
            [
                "gz",
                "model",
                "-w",
                self.world,
                "-m",
                model,
                "-x",
                str(pose.x),
                "-y",
                str(pose.y),
                "-z",
                str(pose.z),
                "-R",
                "0",
                "-P",
                "0",
                "-Y",
                str(pose.yaw),
            ]
        )

    def set_joint_position(self, model: str, joint: str, position: float) -> None:
        self._run(
            [
                "gz",
                "joint",
                "-w",
                self.world,
                "-m",
                model,
                "-j",
                joint,
                "--pos-t",
                str(position),
            ]
        )

    def get_pose(self, model: str) -> Pose | None:
        proc = self._run(
            ["gz", "model", "-w", self.world, "-m", model, "-p"],
            check=False,
        )
        if proc.returncode != 0:
            return None
        text = (proc.stdout or "").strip()
        # Classic 11: single line "x y z roll pitch yaw"
        parts = text.split()
        if len(parts) >= 6:
            try:
                return Pose(
                    float(parts[0]),
                    float(parts[1]),
                    float(parts[2]),
                    float(parts[5]),
                )
            except ValueError:
                pass
        m = re.search(
            r"Pose\s*\[([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\].*\[([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)\]",
            proc.stdout + proc.stderr,
        )
        if m:
            return Pose(float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(6)))
        return None

    def move_base_linear(
        self,
        model: str,
        target: Pose,
        steps: int = 40,
        pause_s: float = 0.05,
    ) -> None:
        current = self.get_pose(model) or target
        for t in range(1, steps + 1):
            alpha = t / steps
            x = current.x + (target.x - current.x) * alpha
            y = current.y + (target.y - current.y) * alpha
            z = max(current.z, 0.12)
            yaw = current.yaw + (target.yaw - current.yaw) * alpha
            self.set_pose(model, Pose(x, y, z, yaw))
            if pause_s:
                time.sleep(pause_s)

    def fork_on_fork_tip(self, robot: str, fork_offset: float, carry_z: float) -> Pose:
        rp = self.get_pose(robot) or Pose(0, 0, 0.12, 0)
        return Pose(
            rp.x + fork_offset * math.cos(rp.yaw),
            rp.y + fork_offset * math.sin(rp.yaw),
            carry_z,
            rp.yaw,
        )