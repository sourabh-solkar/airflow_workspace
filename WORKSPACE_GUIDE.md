# Airflow workspace (clean layout)

| Guide | Topic |
|-------|--------|
| **[docs/SYSTEM_OVERVIEW.md](docs/SYSTEM_OVERVIEW.md)** | Warehouse + Gazebo + Airflow — **full map & how pros do it** |
| **[AIRFLOW.md](AIRFLOW.md)** | Why / when Airflow, alternatives |
| **[sdf/WAREHOUSE.md](sdf/WAREHOUSE.md)** | Gazebo runbook |

## What’s in this folder

```text
airflow_workspace/
├── airflow/                 ← AIRFLOW_HOME (config, DAGs, DB, logs)
│   ├── airflow.cfg
│   ├── dags/                ← **your code** (only place you edit DAGs)
│   ├── plugins/
│   └── logs/                ← created when you run Airflow
├── airflow_env/             ← Python venv with Apache Airflow 2.10.2
└── WORKSPACE_GUIDE.md
```

**Ignore** everything under `airflow_env/lib/` — that is the installed Airflow package, not your project.

---

## Start from scratch (every time you work)

```bash
cd /home/sourabh/airflow_workspace
source airflow_env/bin/activate
export AIRFLOW_HOME=/home/sourabh/airflow_workspace/airflow

# one terminal:
airflow standalone
```

- UI: http://localhost:8080  
- First run of `standalone` creates admin user (see `airflow/standalone_admin_password.txt` if present).

---

## Your DAG

- File: `airflow/dags/hello_world.py`
- DAG id in UI: `hello_world`
- New DAGs are **paused** — turn the toggle on, then **Trigger DAG**.

---

## Useful commands

```bash
export AIRFLOW_HOME=/home/sourabh/airflow_workspace/airflow
source airflow_env/bin/activate

airflow dags list
airflow dags list-import-errors
```

---

## Reset runtime only (keep DAGs + cfg)

```bash
rm -rf "$AIRFLOW_HOME/logs" "$AIRFLOW_HOME/airflow.db" "$AIRFLOW_HOME/airflow-webserver.pid"
airflow db migrate
```

---

## Config highlights (`airflow/airflow.cfg`)

| Setting | Value |
|---------|--------|
| `dags_folder` | `.../airflow/dags` |
| `load_examples` | `False` |
| `executor` | `SequentialExecutor` |
| `web_server_port` | `8080` |

Always set `AIRFLOW_HOME` to `/home/sourabh/airflow_workspace/airflow` so the UI reads the same DAGs you edit.