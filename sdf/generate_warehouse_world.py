#!/usr/bin/env python3
"""Generate warehouse_world.sdf for Gazebo Classic 11."""

from __future__ import annotations

import json
import math
from pathlib import Path

# --- Warehouse layout (meters) ---
FLOOR_L = 48.0
FLOOR_W = 36.0
WALL_H = 4.0
WALL_T = 0.2

AISLE_W = 3.2          # AMR / forklift aisle
RACK_ROWS = 4
RACK_COLS = 8
RACK_W = 2.0           # along row
RACK_D = 1.0           # depth (one side of aisle)
RACK_H = 3.2
SHELF_LAYERS = 4

STAGING_X = -FLOOR_L / 2 + 4.0   # inbound/outbound staging near west wall
DOCK_X = -FLOOR_L / 2 + 1.5
ROBOT_SPAWN = (STAGING_X + 4.0, 0.0)
# Dedicated put-away slots (AMR places picked pallets here)
PUT_SLOTS = {
    "put_slot_a": (STAGING_X, -10.0),
    "put_slot_b": (STAGING_X, 10.0),
    "put_slot_c": (STAGING_X + 2.0, 0.0),
}

OUTPUT = Path(__file__).resolve().parent / "warehouse_world.sdf"
CONFIG_DIR = Path(__file__).resolve().parent.parent / "warehouse" / "config"


def indent(level: int) -> str:
    return "  " * level


def box_collision_visual(name: str, size: str, mat: str, level: int) -> str:
    i = indent(level)
    return f"""{i}<collision name="{name}_col">
{i}  <geometry><box><size>{size}</size></box></geometry>
{i}</collision>
{i}<visual name="{name}_vis">
{i}  <geometry><box><size>{size}</size></box></geometry>
{i}  <material><ambient>{mat}</ambient></material>
{i}</visual>
"""


def rack_model(model_name: str, pose: tuple[float, float, float], level: int) -> str:
    """Static selective rack: uprights + shelves + optional pallet slots."""
    x, y, z = pose
    i = indent(level)
    ii = indent(level + 1)
    parts = []
    leg = 0.08
    shelf_t = 0.04
    layer_h = RACK_H / SHELF_LAYERS

    # Four uprights
    for lx, ly in [
        (-RACK_W / 2 + leg, -RACK_D / 2 + leg),
        (RACK_W / 2 - leg, -RACK_D / 2 + leg),
        (-RACK_W / 2 + leg, RACK_D / 2 - leg),
        (RACK_W / 2 - leg, RACK_D / 2 - leg),
    ]:
        parts.append(
            f"{ii}<visual name='leg_{lx}_{ly}'><pose>{lx} {ly} {RACK_H/2} 0 0 0</pose>"
            f"<geometry><box><size>{leg} {leg} {RACK_H}</size></box></geometry>"
            f"<material><ambient>0.25 0.25 0.28 1</ambient></material></visual>"
        )

    # Shelves
    for layer in range(SHELF_LAYERS):
        sz = layer * layer_h + shelf_t
        parts.append(
            f"{ii}<collision name='shelf_{layer}'><pose>0 0 {sz} 0 0 0</pose>"
            f"<geometry><box><size>{RACK_W} {RACK_D} {shelf_t}</size></box></geometry></collision>"
            f"{ii}<visual name='shelf_{layer}'><pose>0 0 {sz} 0 0 0</pose>"
            f"<geometry><box><size>{RACK_W} {RACK_D} {shelf_t}</size></box></geometry>"
            f"<material><ambient>0.45 0.35 0.2 1</ambient></material></visual>"
        )

    body = "\n".join(parts)
    return f"""{i}<model name="{model_name}">
{i}  <static>true</static>
{i}  <pose>{x} {y} {z} 0 0 0</pose>
{i}  <link name="link">
{body}
{ii}</link>
{i}</model>
"""


def pallet_stack(model_name: str, pose: tuple[float, float], sku_color: str, level: int) -> str:
    x, y = pose
    i = indent(level)
    ii = indent(level + 1)
    ps, pw, ph = 1.2, 0.8, 0.15
    bx, by, bz = 0.5, 0.4, 0.35
    return f"""{i}<model name="{model_name}">
{i}  <static>false</static>
{i}  <pose>{x} {y} {ph/2} 0 0 0</pose>
{i}  <link name="link">
{box_collision_visual("pallet", f"{ps} {pw} {ph}", "0.55 0.45 0.3 1", level + 1)}
{ii}<visual name="box"><pose>0 0 {ph/2 + bz/2} 0 0 0</pose>
{ii}  <geometry><box><size>{bx} {by} {bz}</size></box></geometry>
{ii}  <material><ambient>{sku_color}</ambient></material>
{ii}</visual>
{ii}<collision name="box_col"><pose>0 0 {ph/2 + bz/2} 0 0 0</pose>
{ii}  <geometry><box><size>{bx} {by} {bz}</size></box></geometry>
{ii}</collision>
{ii}</link>
{i}</model>
"""


def wall_segment(name: str, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, level: int) -> str:
    i = indent(level)
    return f"""{i}<model name="{name}">
{i}  <static>true</static>
{i}  <pose>{cx} {cy} {cz} 0 0 0</pose>
{i}  <link name="link">
{box_collision_visual("wall", f"{sx} {sy} {sz}", "0.6 0.6 0.65 1", level + 1)}
{i}  </link>
{i}</model>
"""


def aisle_stripe(cx: float, cy: float, length: float, width: float, level: int) -> str:
    i = indent(level)
    ii = indent(level + 1)
    return f"""{i}<model name="stripe_{cx}_{cy}">
{i}  <static>true</static>
{i}  <pose>{cx} {cy} 0.002 0 0 0</pose>
{i}  <link name="link">
{ii}<visual name="v"><geometry><box><size>{length} {width} 0.004</size></box></geometry>
{ii}  <material><ambient>0.95 0.85 0.1 1</ambient></material></visual>
{i}  </link>
{i}</model>
"""


def zone_marker(name: str, cx: float, cy: float, label_z: float, size: float, color: str, level: int) -> str:
    i = indent(level)
    return f"""{i}<model name="zone_{name}">
{i}  <static>true</static>
{i}  <pose>{cx} {cy} 0.01 0 0 0</pose>
{i}  <link name="link">
{box_collision_visual("pad", f"{size} {size} 0.02", color, level + 1)}
{i}  </link>
{i}</model>
"""


def compute_rack_positions() -> list[tuple[str, float, float]]:
    """Double-sided aisle layout: pairs of racks face each other across aisles."""
    positions = []
    # Block of racks centered in floor
    block_w = RACK_COLS * RACK_W + (RACK_COLS - 1) * 0.1
    start_x = -block_w / 2 + RACK_W / 2
    row_pitch = RACK_D * 2 + AISLE_W
    start_y = -(RACK_ROWS - 1) * row_pitch / 2

    idx = 0
    for row in range(RACK_ROWS):
        aisle_y = start_y + row * row_pitch
        for col in range(RACK_COLS):
            x = start_x + col * (RACK_W + 0.1)
            # North side of aisle
            positions.append((f"rack_{row}_{col}_n", x, aisle_y + RACK_D / 2))
            # South side
            positions.append((f"rack_{row}_{col}_s", x, aisle_y - RACK_D / 2))
            idx += 1
    return positions


def embed_amr_model(level: int = 2) -> str:
    """Insert warehouse_amr model XML into the world."""
    model_path = Path(__file__).resolve().parent / "models" / "warehouse_amr" / "model.sdf"
    text = model_path.read_text(encoding="utf-8")
    start = text.index("<model ")
    end = text.index("</model>") + len("</model>")
    block = text[start:end]
    rx, ry = ROBOT_SPAWN
    block = block.replace(
        "<pose>-16 0 0.12 0 0 0</pose>",
        f"<pose>{rx} {ry} 0.12 0 0 0</pose>",
    )
    prefix = indent(level)
    return "\n".join(prefix + line if line.strip() else line for line in block.splitlines())


def write_locations_config(inv_items: list[dict]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "world": "warehouse_world",
        "robot_model": "warehouse_amr",
        "robot_spawn": {"x": ROBOT_SPAWN[0], "y": ROBOT_SPAWN[1], "z": 0.12, "yaw": 0},
        "fork_offset_m": 0.55,
        "carry_height_m": 0.38,
        "zones": {
            "dock_inbound": {"x": DOCK_X, "y": 0, "z": 0, "yaw": 0},
            "staging_pick": {"x": STAGING_X, "y": -6, "z": 0, "yaw": 0},
            "staging_pack": {"x": STAGING_X, "y": 6, "z": 0, "yaw": 0},
        },
        "put_slots": {
            name: {"x": px, "y": py, "z": 0.15, "yaw": 0}
            for name, (px, py) in PUT_SLOTS.items()
        },
        "inventory": {
            item["model"]: {
                "sku": item["sku"],
                "x": item["x"],
                "y": item["y"],
                "status": "at_rack",
                "slot": None,
            }
            for item in inv_items
        },
    }
    (CONFIG_DIR / "locations.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    racks = compute_rack_positions()
    models: list[str] = []

    # Floor
    models.append(f"""    <model name="warehouse_floor">
      <static>true</static>
      <link name="link">
        <collision name="floor">
          <geometry><plane><normal>0 0 1</normal><size>{FLOOR_L} {FLOOR_W}</size></plane></geometry>
        </collision>
        <visual name="floor">
          <geometry><plane><normal>0 0 1</normal><size>{FLOOR_L} {FLOOR_W}</size></plane></geometry>
          <material><ambient>0.35 0.35 0.38 1</ambient></material>
        </visual>
      </link>
    </model>""")

    # Perimeter walls
    hl, hw = FLOOR_L / 2, FLOOR_W / 2
    models.append(wall_segment("wall_north", 0, hw + WALL_T / 2, WALL_H / 2, FLOOR_L + WALL_T * 2, WALL_T, WALL_H, 2))
    models.append(wall_segment("wall_south", 0, -hw - WALL_T / 2, WALL_H / 2, FLOOR_L + WALL_T * 2, WALL_T, WALL_H, 2))
    models.append(wall_segment("wall_east", hl + WALL_T / 2, 0, WALL_H / 2, WALL_T, FLOOR_W, WALL_H, 2))
    models.append(wall_segment("wall_west", -hl - WALL_T / 2, 0, WALL_H / 2, WALL_T, FLOOR_W, WALL_H, 2))

    # Main longitudinal aisle stripes (navigation hints)
    for row in range(RACK_ROWS):
        aisle_y = -(RACK_ROWS - 1) * (RACK_D * 2 + AISLE_W) / 2 + row * (RACK_D * 2 + AISLE_W)
        models.append(aisle_stripe(0, aisle_y, FLOOR_L - 8, 0.15, 2))

    # Racks
    for name, x, y in racks:
        models.append(rack_model(name, (x, y, 0), 2))

    # Sample inventory (SKU A/B/C) on a few rack fronts
    sku_colors = ["0.8 0.2 0.2 1", "0.2 0.5 0.8 1", "0.2 0.7 0.3 1"]
    sku_names = ["SKU-A", "SKU-B", "SKU-C"]
    inv_meta: list[dict] = []
    for i, (rname, x, y) in enumerate(racks[:12]):
        ox = x + 0.35 * (1 if i % 2 else -1)
        oy = y + 0.35 * (1 if "_n" in rname else -1)
        models.append(pallet_stack(f"inv_{i}", (ox, oy), sku_colors[i % 3], 2))
        inv_meta.append({"model": f"inv_{i}", "sku": sku_names[i % 3], "x": ox, "y": oy})

    # Zones: dock, staging, charge, dedicated put slots
    models.append(zone_marker("dock_inbound", DOCK_X, 0, 0, 3.0, "0.2 0.6 0.9 1", 2))
    models.append(zone_marker("staging_pick", STAGING_X, -6, 0, 4.0, "0.9 0.5 0.1 1", 2))
    models.append(zone_marker("staging_pack", STAGING_X, 6, 0, 4.0, "0.9 0.3 0.5 1", 2))
    models.append(zone_marker("charge_01", hl - 3, -hw + 3, 0, 2.5, "0.3 0.9 0.4 1", 2))
    models.append(zone_marker("put_slot_a", PUT_SLOTS["put_slot_a"][0], PUT_SLOTS["put_slot_a"][1], 0, 2.5, "0.4 0.2 0.8 1", 2))
    models.append(zone_marker("put_slot_b", PUT_SLOTS["put_slot_b"][0], PUT_SLOTS["put_slot_b"][1], 0, 2.5, "0.85 0.2 0.85 1", 2))
    models.append(zone_marker("put_slot_c", PUT_SLOTS["put_slot_c"][0], PUT_SLOTS["put_slot_c"][1], 0, 2.5, "0.2 0.75 0.85 1", 2))

    models.append(embed_amr_model(4))
    write_locations_config(inv_meta)

    world_body = "\n".join(models)
    rx, ry = ROBOT_SPAWN
    # Camera starts near the AMR (south-west, elevated, looking at robot)
    gui_camera = f"""    <gui fullscreen='0'>
      <camera name='user_camera'>
        <pose>{rx - 3.5} {ry - 5.0} 4.0 0 0.4 0.9</pose>
        <view_controller>orbit</view_controller>
        <projection_type>perspective</projection_type>
      </camera>
    </gui>"""

    sdf = f"""<?xml version="1.0" ?>
<sdf version="1.6">
  <world name="warehouse_world">
    <gravity>0 0 -9.8066</gravity>
    <physics type="ode">
      <max_step_size>0.004</max_step_size>
      <real_time_factor>1</real_time_factor>
      <real_time_update_rate>250</real_time_update_rate>
    </physics>
    <scene>
      <ambient>0.45 0.45 0.5 1</ambient>
      <background>0.25 0.28 0.32 1</background>
      <shadows>true</shadows>
    </scene>
    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 20 0.3 0.4 0</pose>
      <diffuse>0.9 0.9 0.88 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.3 -0.4 -1</direction>
    </light>

{world_body}
{gui_camera}
  </world>
</sdf>
"""
    OUTPUT.write_text(sdf, encoding="utf-8")
    print(f"Wrote {OUTPUT} ({len(racks)} rack units, floor {FLOOR_L}x{FLOOR_W} m)")


if __name__ == "__main__":
    main()