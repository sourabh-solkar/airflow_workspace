#!/usr/bin/env python3
"""Manual AMR control (Gazebo Classic must be running)."""

from __future__ import annotations

import argparse
import math
import sys
import termios
import tty

from gazebo_bridge import GazeboBridge, Pose


def apply_key(pose: Pose, key: str, step: float, yaw_step: float) -> bool:
    k = key.lower()
    c, s = math.cos(pose.yaw), math.sin(pose.yaw)
    if k == "w":
        pose.x += c * step
        pose.y += s * step
        return True
    if k == "s":
        pose.x -= c * step
        pose.y -= s * step
        return True
    if k == "a":
        pose.yaw += yaw_step
        return True
    if k == "d":
        pose.yaw -= yaw_step
        return True
    if k == "e":
        pose.x += s * step
        pose.y -= c * step
        return True
    if k == "f":
        pose.x -= s * step
        pose.y += c * step
        return True
    return False


def read_key_raw() -> str:
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            ch += sys.stdin.read(2)
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _run_motion_keys(
    bridge: GazeboBridge,
    robot: str,
    pose: Pose,
    keys: str,
    step: float,
    yaw_step: float,
) -> int:
    n = 0
    for ch in keys:
        if ch in ("x", " ", "\t", ","):
            continue
        if not apply_key(pose, ch, step, yaw_step):
            continue
        pose.z = 0.12
        bridge.set_pose(robot, pose)
        n += 1
    return n


def loop_simple(bridge: GazeboBridge, robot: str, pose: Pose, step: float, yaw_step: float) -> None:
    print("Simple mode — press Enter after each line:")
    print("  w/s/a/d/e/f = move/turn (one key, or many:  wwwww  = 5× forward)")
    print("  w 10  = forward 10 steps |  lift  |  x = quit")
    fork_up = False
    while True:
        cmd = input("amr> ").strip().lower()
        if not cmd:
            continue
        if cmd in ("x", "quit", "exit"):
            break
        if cmd == "lift":
            fork_up = not fork_up
            bridge.set_joint_position(robot, "fork_lift", 0.28 if fork_up else 0.02)
            print("fork", "up" if fork_up else "down")
            continue
        # "w 10" or "w10"
        parts = cmd.split()
        if len(parts) == 2 and parts[0] in "wsadef" and parts[1].isdigit():
            repeated = parts[0] * int(parts[1])
            moved = _run_motion_keys(bridge, robot, pose, repeated, step, yaw_step)
            print(f"  -> {moved} steps | x={pose.x:.2f} y={pose.y:.2f} yaw={math.degrees(pose.yaw):.1f}°")
            continue
        if all(c in "wsadef" for c in cmd):
            moved = _run_motion_keys(bridge, robot, pose, cmd, step, yaw_step)
            print(f"  -> {moved} steps | x={pose.x:.2f} y={pose.y:.2f} yaw={math.degrees(pose.yaw):.1f}°")
            continue
        print("Try: w | www | w 8 | lift | x")


def loop_raw(bridge: GazeboBridge, robot: str, pose: Pose, step: float, yaw_step: float) -> None:
    print("Raw keyboard: W/S/A/D move, E/F strafe, L fork, X quit (focus this terminal)")
    fork_up = False
    while True:
        ch = read_key_raw()
        if ch in ("x", "X", "\x03"):
            break
        if ch in ("l", "L"):
            fork_up = not fork_up
            bridge.set_joint_position(robot, "fork_lift", 0.28 if fork_up else 0.02)
            continue
        if ch.startswith("\x1b"):
            continue
        if apply_key(pose, ch, step, yaw_step):
            pose.z = 0.12
            bridge.set_pose(robot, pose)
            print(
                f"\r x={pose.x:.2f} y={pose.y:.2f} yaw={math.degrees(pose.yaw):.0f}   ",
                end="",
                flush=True,
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Teleop warehouse_amr in Gazebo Classic")
    parser.add_argument(
        "--mode",
        choices=("simple", "raw"),
        default="simple",
        help="simple=type w+Enter (works in Cursor); raw=WASD instant (needs real terminal)",
    )
    parser.add_argument("--step", type=float, default=0.4, help="meters per move")
    args = parser.parse_args()

    bridge = GazeboBridge()
    robot = "warehouse_amr"
    pose = bridge.ensure_connected(robot)
    yaw_step = 0.12

    print(f"Connected to {robot} at x={pose.x:.2f} y={pose.y:.2f}")
    if args.mode == "raw" and not sys.stdin.isatty():
        print("WARNING: not a TTY — switching to simple mode")
        args.mode = "simple"

    if args.mode == "simple":
        loop_simple(bridge, robot, pose, args.step, yaw_step)
    else:
        loop_raw(bridge, robot, pose, args.step, yaw_step)
    print("bye")


if __name__ == "__main__":
    main()