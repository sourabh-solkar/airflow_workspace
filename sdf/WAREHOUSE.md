# Simulated warehouse (Gazebo Classic)

**Architecture & concepts:** [docs/SYSTEM_OVERVIEW.md](../docs/SYSTEM_OVERVIEW.md)

End-to-end **warehouse management** stack: start with this **digital twin**, then add robots (ROS), inventory/WMS logic, and **Airflow** to orchestrate orders.

## What you have now

| Asset | Description |
|--------|-------------|
| `warehouse_world.sdf` | Warehouse + **warehouse_amr** fork robot + movable pallets |
| `generate_warehouse_world.py` | Regenerate layout (aisle width, rows/cols, zones) |
| `models/warehouse_amr/` | AMR SDF (fork lift joint) |
| `warehouse/pick_place_controller.py` | Pick at rack → place in **put_slot_*** |
| `warehouse/config/locations.json` | Zone coordinates + inventory (auto-generated) |
| `warehouse/slot_optimizer.py` | Slot choice stub (**future AI** goes here) |

### Zones (colored pads on the floor)

| Zone model name | Purpose |
|-----------------|--------|
| `zone_dock_inbound` | West dock – inbound trucks (blue) |
| `zone_staging_pick` | Pick staging (orange) |
| `zone_staging_pack` | Pack / outbound staging (pink) |
| `zone_charge_01` | AMR charging (green) |
| `zone_put_slot_a` / `_b` / `_c` | **Dedicated put-away** (purple tones) — AMR places pallets here |

Model **`warehouse_amr`** spawns west of staging (fork truck). Aisle centerlines are **yellow stripes**.

### Layout defaults

- Floor: **48 m × 36 m**
- Aisle width: **3.2 m** (forklift / AMR friendly)
- **4** aisle rows × **8** column pairs → racks on both sides of each aisle
- Rack height **3.2 m**, **4** shelf levels

## Run in Gazebo

```bash
killall -9 gzserver gzclient gazebo 2>/dev/null
cd /home/sourabh/airflow_workspace
gazebo sdf/warehouse_world.sdf
```

Regenerate after editing layout:

```bash
python3 sdf/generate_warehouse_world.py
gazebo sdf/warehouse_world.sdf
```

**Performance:** Large world; if FPS is low, reduce `RACK_ROWS` / `RACK_COLS` in the generator script.

### Why the robot does not move by itself

Loading the world **only spawns** `warehouse_amr`. It has **no autopilot** until you run the Python mission (or teleop).

- **Automated pick & place** → `pick_place_controller.py` (moves robot + pallet).
- **Manual driving** → `teleop_amr.py` (WASD keys).
- The Gazebo **Insert** menu does not drive robots; **Airflow** only runs the mission if Gazebo is already up.

Click **Play** ▶ in Gazebo so physics/time run (recommended).

### AMR pick & place (Gazebo must be running)

Terminal 1:

```bash
killall -9 gzserver gzclient gazebo 2>/dev/null
cd /home/sourabh/airflow_workspace
gazebo sdf/warehouse_world.sdf
```

Terminal 2 — run one mission (`inv_0` → optimized put slot):

```bash
cd /home/sourabh/airflow_workspace/warehouse
./run_pick_mission.sh inv_0
# same as: python3 pick_place_controller.py --payload inv_0
```

**Manual control** (use **simple** mode in Cursor IDE — type key + Enter):

```bash
python3 teleop_amr.py
# w + Enter = forward | s back | a/d turn | e/f strafe | lift | x quit
```

Use a normal Linux terminal for instant WASD: `python3 teleop_amr.py --mode raw`

If the robot jumps or does not move: restart Gazebo after `python3 sdf/generate_warehouse_world.py`, click **Play**, then teleop in a **second** terminal.

Dry-run (no `gz` calls):

```bash
python3 pick_place_controller.py --payload inv_0 --dry-run
```

State is saved in `warehouse/config/inventory_state.json` (slot occupancy, `on_amr` / `in_slot`).

**Future AI:** replace heuristics in `warehouse/slot_optimizer.py` to minimize travel, balance aisles, or learn from simulation rewards.

### Automatic pick-and-place logic (already in repo)

| Step | Code |
|------|------|
| Where is the box? | `warehouse/config/inventory_state.json` + `locations.json` |
| Where to put it? | `slot_optimizer.choose_put_slot()` (swap for AI later) |
| Drive + fork + carry | `pick_place_controller.PickPlaceController` |
| Talk to Gazebo | `gazebo_bridge.py` (`gz model`, `gz joint`) |

Commands (Gazebo **Play** on, terminal 2):

```bash
# One box -> best slot (SKU-A→put_slot_a, etc.)
python3 pick_place_controller.py --payload inv_0

# Force destination
python3 pick_place_controller.py --payload inv_1 --slot put_slot_b

# Every box still on racks
python3 pick_place_controller.py --all
```

To change **rules**, edit `choose_put_slot()` in `warehouse/slot_optimizer.py`.  
To change **motion**, edit `pick()` / `place()` in `pick_place_controller.py`.

---

## End-to-end architecture (target)

```text
┌─────────────────────────────────────────────────────────────┐
│  Airflow (airflow/dags/)                                     │
│  Order DAG: ingest orders → assign picks → notify completion │
└──────────────────────────┬──────────────────────────────────┘
                           │ triggers / monitors
┌──────────────────────────▼──────────────────────────────────┐
│  WMS / inventory (DB or API) – SKUs, locations, order lines  │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  Robot bridge (ROS / MQTT / custom Python)                   │
│  Nav goals, pick confirmations, battery                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│  Gazebo Classic – warehouse_world.sdf + robot model(s)        │
└─────────────────────────────────────────────────────────────┘
```

### Suggested phases

1. **Simulation (now)** – Walk the warehouse in Gazebo; note zone poses for later waypoints.
2. **Robot** – Add a differential-drive or fork model (ROS `diff_drive`, `move_base` or Nav2 if you move to ROS 2 + newer sim).
3. **Inventory** – Map `inv_*` models to SKU IDs and rack coordinates (CSV/SQLite).
4. **Orchestration** – Airflow DAG: daily replenishment, order wave, “simulate pick” bash/Python tasks until ROS is wired.

See `airflow/dags/warehouse_order_flow.py` (skeleton) for orchestration stubs.

---

## Customizing the building

Edit top of `generate_warehouse_world.py`:

```python
FLOOR_L, FLOOR_W = 48.0, 36.0
AISLE_W = 3.2
RACK_ROWS = 4
RACK_COLS = 8
```

Then regenerate and reload the world.

For **custom shapes**, import meshes into `sdf/models/` and replace rack visuals with `<mesh>` (see project docs in parent `AIRFLOW.md` / earlier Gazebo notes).

---

## Next steps

- Insert a robot: download a Gazebo 11-compatible AGV model into `~/.gazebo/models/`.
- Export zone poses: use Gazebo GUI to read poses and build a `waypoints.yaml`.
- Connect Airflow tasks to a small `warehouse_service.py` API that logs pick/stow events.