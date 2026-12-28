# Your warehouse project — explained in plain language

This guide tells you **what each folder and file is for**, **what happens when you run things**, and **how real companies do similar work**—without assuming you already know robotics or data engineering.

**Technical words** appear in **[brackets]** the first time they matter. A short **[glossary]** is at the end.

**Commands** (copy-paste steps) live in [sdf/WAREHOUSE.md](../sdf/WAREHOUSE.md) and [WORKSPACE_GUIDE.md](../WORKSPACE_GUIDE.md).

---

## The whole idea in one paragraph

You built a **computer game warehouse** ([Gazebo] simulator) with a **robot forklift** that can **grab boxes** and **drop them in marked spots**. A set of **Python scripts** (`warehouse/`) decides *what* to move and *where* to put it. **[Apache Airflow]** is the **office manager** that can run those steps in order (like a checklist for “handle an order”)—it does **not** replace the robot driver script; it **starts** it when you want.

Later you can add **[AI]** to choose storage spots in a smarter way. Today that part uses simple rules.

---

## Real life vs your project

| In a real warehouse | In your project |
|---------------------|-----------------|
| Building, shelves, boxes | File `sdf/warehouse_world.sdf` opened in **[Gazebo]** |
| Forklift or robot | Model `warehouse_amr` (looks like a small truck with a fork) |
| Driver or robot brain | `warehouse/pick_place_controller.py` |
| “Where is product X?” spreadsheet / system | `warehouse/inventory_store.py` + JSON files |
| “Put this in bay 3 or 7?” decision | `warehouse/slot_optimizer.py` |
| Manager scheduling the day’s work | Airflow **[DAG]** `warehouse_order_flow` |

---

## What happens when you run automatic pick & place

Think of it as a **recipe**:

1. You **start the 3D world** ([Gazebo] must stay open; press **Play**).
2. You run **`python3 pick_place_controller.py --payload inv_0`** (or Airflow runs the same command for you).
3. The script **reads** where boxes and zones are (`locations.json`) and **what’s already moved** (`inventory_state.json`).
4. It **chooses a drop zone** (e.g. purple pad `put_slot_a`) using `slot_optimizer.py`.
5. It **moves the robot** in the sim step by step (`gazebo_bridge.py` talks to Gazebo using `gz` commands).
6. It **“picks”** the box by moving it onto the fork (in the sim, the box position follows the fork).
7. It **drives** to the drop zone and **“places”** the box there.
8. It **updates the JSON** so the box status is “in slot” instead of “on shelf.”

Nothing moves if Gazebo is **not** running—same as a game not running when the app is closed.

---

## Folder map — what is what

```text
airflow_workspace/
│
├── airflow/                    ← Airflow’s “home” on disk [AIRFLOW_HOME]
│   ├── dags/                   ← Workflow recipes [DAGs] live here
│   │   ├── hello_world.py      ← Tiny practice workflow
│   │   └── warehouse_order_flow.py  ← Warehouse checklist (includes pick/place step)
│   └── airflow.cfg             ← Settings (where DAGs live, database, etc.)
│
├── warehouse/                  ← YOUR warehouse “brain” (most important app code)
│   ├── pick_place_controller.py   ← Full trip: go → pick → carry → place
│   ├── gazebo_bridge.py           ← Sends move commands into Gazebo
│   ├── inventory_store.py       ← Remembers box locations and status
│   ├── slot_optimizer.py        ← Picks WHICH drop pad (future [AI] here)
│   ├── teleop_amr.py            ← Drive robot yourself (testing)
│   └── config/
│       ├── locations.json       ← Map coordinates (auto-generated)
│       └── inventory_state.json ← Live “who moved where” (runtime file)
│
├── sdf/                        ← 3D world & robot **files** for Gazebo
│   ├── warehouse_world.sdf    ← The whole warehouse scene
│   ├── generate_warehouse_world.py  ← Rebuilds warehouse + locations.json
│   └── models/warehouse_amr/  ← Robot 3D definition [SDF]
│
├── docs/                       ← Reading material (you are here)
├── airflow_env/                ← Python environment with Airflow installed (ignore lib/ inside)
├── WORKSPACE_GUIDE.md          ← How to start Airflow
└── AIRFLOW.md                  ← What Airflow is and when people use it
```

### If you want to change something

| You want to… | Edit this |
|--------------|-----------|
| Bigger building, more shelves | `sdf/generate_warehouse_world.py` → run it again |
| Robot look / fork height | `sdf/models/warehouse_amr/model.sdf` → regenerate world |
| How pick & place behaves | `warehouse/pick_place_controller.py` |
| Rules for “which pad to use” | `warehouse/slot_optimizer.py` |
| Order checklist steps | `airflow/dags/warehouse_order_flow.py` |

---

## Layer 1 — The 3D world ([Gazebo])

**Plain language:** This is the **visual factory floor** on your screen.

| File | What it is |
|------|------------|
| `warehouse_world.sdf` | Whole scene: floor, walls, shelves, boxes `inv_0`…`inv_11`, robot, colored zones |
| `models/warehouse_amr/model.sdf` | The robot’s shape and fork that can go up/down |
| `generate_warehouse_world.py` | Script that **draws** the warehouse math and saves the big world file |

**How you talk to it:**

- Command `gazebo sdf/warehouse_world.sdf` starts the **[simulator]**.
- While it runs, other commands like `gz model …` can move the robot (our Python uses this).

**Honest limit:** The robot does **not** drive like a Tesla with cameras. It **jumps along a path** we script. Real companies often add **[ROS]** navigation later. Your setup is good for **learning the pieces**.

---

## Layer 2 — Warehouse brain (`warehouse/`)

**Plain language:** This is **everything that knows about boxes and jobs**, separate from the 3D graphics.

### `pick_place_controller.py` — the “driver on a mission”

Runs one job: **go to box → lift fork → carry → put on colored pad → update records**.

### `inventory_store.py` — the “stock notebook”

Each box has:

| Idea | Stored as |
|------|-----------|
| Product type | `sku` (e.g. SKU-A) |
| On shelf / on robot / in drop pad | `status`: `at_rack` → `on_amr` → `in_slot` |
| Which pad | `slot` (e.g. `put_slot_b`) |

In big companies this lives in a **[WMS]** (warehouse management system) database—not JSON files.

### `slot_optimizer.py` — “where should we put it?”

Today: simple rules (SKU-A likes pad A).  
Tomorrow: your **[AI]** or optimizer (shortest drive, fullest aisles, etc.).

**Good habit (pros do this):** keep **decisions** here, **driving** in `pick_place_controller`, **scheduling** in Airflow.

### `gazebo_bridge.py` — translator to the sim

Python calls → `gz` commands → Gazebo moves models.  
Later the same idea wraps **real robot APIs** instead of `gz`.

### `teleop_amr.py` — manual override

You type `w` + Enter to nudge forward—useful when debugging. Not how a real site runs all day.

---

## Layer 3 — Office manager ([Apache Airflow])

**Plain language:** Airflow runs **lists of tasks** with **history** (“step 3 failed at 2am”) and **retries**.

Your warehouse **[DAG]** (directed acyclic graph = workflow with no loops) is `warehouse_order_flow`:

```text
start
  → read orders (placeholder today)
  → assign picks (placeholder)
  → plan dispatch (placeholder)
  → amr_pick_and_place  ← REALLY runs pick_place_controller.py
  → confirm shipment (placeholder)
→ end
```

| Airflow **is** | Airflow **is not** |
|----------------|-------------------|
| Scheduler for business steps | The robot’s real-time brain |
| Good for “run this script after that” | Running inside Gazebo |
| Audit trail in its UI | A full inventory system alone |

Heavy thinking stays in `warehouse/`; Airflow **kicks off** work.

---

## The two JSON config files

| File | What it’s for |
|------|----------------|
| `warehouse/config/locations.json` | **Map**: shelf coords, dock, drop pads—created when you run `generate_warehouse_world.py` |
| `warehouse/config/inventory_state.json` | **Live story**: which box moved where—created on first mission |

Reset story: delete `inventory_state.json`, restart Gazebo, run missions again.

---

## How companies usually split the work

You are copying the **shape** of a real stack, at homework scale:

```text
Orders ([OMS] / [ERP])
    ↓
Inventory system ([WMS])     ← you: inventory_store
    ↓
“Do these moves” ([WES])     ← you: pick_place_controller
    ↓
Robot fleet / drivers        ← you: gazebo_bridge (+ real SDK later)
    ↓
Optional 3D copy ([digital twin])  ← you: Gazebo world
```

| **[Bracket] term** | Plain meaning | Your file |
|--------------------|---------------|-----------|
| [WMS] | Tracks stock and locations | `inventory_store.py` |
| [WES] | Executes “move X to Y” tasks | `pick_place_controller.py` |
| [OMS] | Customer orders | stub in Airflow DAG |
| [AMR] | Autonomous mobile robot | `warehouse_amr` |
| [Digital twin] | Computer copy of the building | `warehouse_world.sdf` |
| [SKU] | Product code | SKU-A, SKU-B, … on boxes |

**What pros extra-care about (you can add later):**

- **Don’t mix roles** — deciding *where* vs *driving* vs *scheduling*.
- **One master map** — you already regenerate layout from one Python script.
- **Safe to re-run jobs** — don’t double-move the same box (improve in controller).
- **Logs** — Airflow logs tasks; add prints or logging in `warehouse/` as you grow.
- **Real robots** — safety stops, slow speeds, certified hardware (not in sim-only phase).

---

## Where future [AI] plugs in

```text
  What’s full, what’s empty, how far to drive, etc.
                    ↓
         slot_optimizer.py   ← swap rules for a model
                    ↓
         pick_place_controller.py  ← stays the same “driver”
```

Train the **[AI]** offline (notebooks, simulation). Use it online only to answer: **which pad?**

---

## Glossary — all in one place

| Word | Plain meaning |
|------|----------------|
| [Gazebo] | Free 3D robot simulator (your warehouse “game”) |
| [SDF] | Text format describing 3D models/worlds for Gazebo |
| [DAG] | Airflow workflow: ordered tasks, no circular dependencies |
| [Apache Airflow] | Tool to schedule and monitor multi-step jobs |
| [AIRFLOW_HOME] | Folder `airflow/` where Airflow keeps config and DAGs |
| [AMR] | Robot that drives itself (your `warehouse_amr`) |
| [SKU] | Product ID on a box |
| [Pick] | Take a box from a shelf area |
| [Put-away] | Store a box in a chosen pad |
| [Staging zone] | Temporary colored area (dock, pick, pack) |
| [put_slot_*] | Dedicated purple/cyan pads for placed boxes |
| [gzserver] | Background Gazebo process (must run for `gz` commands) |
| [WMS] | Warehouse management / inventory software |
| [WES] | Software that tells robots what move to do next |
| [ROS] | Robot middleware many teams use with sim + real hardware |
| [Digital twin] | Virtual copy of a building or process |

---

## Simple daily checklist

1. Changed layout? → `python3 sdf/generate_warehouse_world.py`
2. Start world → `gazebo sdf/warehouse_world.sdf` → click **Play**
3. Check robot visible → `gz model -w warehouse_world -m warehouse_amr -p` (six numbers)
4. Auto job → `cd warehouse && python3 pick_place_controller.py --payload inv_0`
5. Optional → start Airflow, trigger `warehouse_order_flow` (Gazebo still must be open)

---

## Summary table

| Layer | Tool | Job in plain English |
|-------|------|----------------------|
| 3D world | [Gazebo] + `sdf/` | Show the building, robot, and boxes |
| Brain | `warehouse/*.py` | Remember stock, decide pad, run the mission |
| Manager | [Airflow] `dags/` | Run the mission as part of a bigger checklist |

You are **not** learning one giant program—you are learning how warehouses **split** simulation, execution, and scheduling. This repo is a **small, clear version** you can grow toward professional tools later.