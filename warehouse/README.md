# Warehouse control package (plain language)

**What this folder is:** the “brain” that knows about boxes and tells the robot what to do in [Gazebo].  
**Not here:** the 3D graphics (`sdf/`) or the office scheduler ([Airflow] in `airflow/dags/`).

Full story: **[docs/SYSTEM_OVERVIEW.md](../docs/SYSTEM_OVERVIEW.md)**.

## Modules

| File | Responsibility |
|------|----------------|
| `gazebo_bridge.py` | Send poses/joints to Gazebo via `gz` CLI |
| `inventory_store.py` | Load/save inventory + slot occupancy |
| `slot_optimizer.py` | Decide `put_slot_*` (future AI hook) |
| `pick_place_controller.py` | Automatic pick → carry → place mission |
| `teleop_amr.py` | Manual driving (debug) |

## Config

| File | Purpose |
|------|---------|
| `config/locations.json` | Generated with `sdf/generate_warehouse_world.py` |
| `config/inventory_state.json` | Runtime state (created on first mission) |

## Quick commands

```bash
# Gazebo must be running with warehouse_world.sdf
python3 pick_place_controller.py --payload inv_0
python3 teleop_amr.py
```