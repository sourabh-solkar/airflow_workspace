# Apache Airflow — what, why, when, and alternatives

A practical guide for this workspace. For **how to run** things here, see [WORKSPACE_GUIDE.md](WORKSPACE_GUIDE.md).

---

## What Airflow is (plain language)

**Apache Airflow** is software that **orchestrates workflows**: it runs many small jobs (tasks) in a **defined order**, on a **schedule** or **on demand**, and keeps **history and logs** so you can see what succeeded or failed.

Airflow is the **manager**. Your scripts, SQL, bash commands, and cloud APIs are the **workers**. Airflow does not usually replace your business logic—it **coordinates** when and how those pieces run.

Core ideas:

| Term | Meaning |
|------|---------|
| **DAG** | One workflow (a pipeline). A container for related tasks. |
| **Task** | One step in that workflow (e.g. “download file”, “run transform”). |
| **Operator** | *How* a task runs (`BashOperator`, Python, SQL, etc.). |
| **DAG run** | One full execution of a DAG at a point in time. |
| **Scheduler** | Decides what should run and when. |
| **Executor** | Runs tasks on your machine or a cluster. |
| **Web UI** | Dashboard to enable DAGs, trigger runs, and read logs. |

Your first example: `airflow/dags/hello_world.py` defines a DAG that runs a single bash `echo`—the smallest possible pipeline.

---

## Why use Airflow?

### Problems it solves well

1. **Many steps that must run in order**  
   Step B must wait for step A. Step C waits for B. You need this reliably every day, not “run three scripts by hand.”

2. **Scheduling**  
   “Every night at 2am”, “every hour”, “only on weekdays”—Airflow’s scheduler handles cadence and records each run.

3. **Visibility**  
   One place to see: Did last night’s pipeline finish? Which task failed? What did the log say?

4. **Retries and failure handling**  
   Transient API or network errors can be retried automatically instead of failing the whole process silently.

5. **Dependencies between pipelines (advanced)**  
   “Start the report DAG only after the ingest DAG has produced dataset X” (datasets / external sensors in Airflow).

6. **Operations at scale**  
   Teams run dozens or hundreds of workflows; Airflow gives a **common pattern** (DAGs as code in Git, reviewable changes, same UI).

### What Airflow is *not* good at

- **Ultra-low-latency** (milliseconds)—it is built for batch/orchestration, not trading or real-time APIs.
- **Simple one-off cron**—a single `crontab` line may be enough; Airflow adds moving parts.
- **Heavy data processing inside Airflow**—big transforms belong in Spark, dbt, warehouses, or your apps; Airflow should **trigger** them, not become the compute engine.
- **Event-driven micro-workflows only**—if everything is “on each Kafka message, do X”, other tools often fit better (see alternatives below).

---

## When to use it

Use Airflow when **most** of these are true:

| Signal | Example |
|--------|---------|
| **Multiple steps** with clear dependencies | ingest → clean → load → notify |
| **Repeating schedule** or frequent manual triggers with audit needs | daily ETL, weekly reports |
| **Failures must be visible and debuggable** | on-call checks the UI or alerts |
| **Workflows as code** in version control matters | team reviews DAG changes in Git |
| **Mix of technologies** | Python + bash + SQL + cloud operators in one pipeline |

**Skip or delay Airflow** when:

- One script, one cron, no dependencies → **cron** or **systemd timer**.
- All logic is SQL in a warehouse → **dbt** (+ scheduler) or warehouse-native jobs.
- Everything is streaming events → **Kafka/Flink/stream processors** or **event workflows**.
- You only need CI/CD (build, test, deploy) → **GitHub Actions**, **GitLab CI**, **Jenkins**.

**Sweet spot:** data engineering and analytics pipelines (ETL/ELT), ML batch training flows, nightly exports, multi-system sync jobs, and any “directed graph of jobs” that runs on a schedule.

---

## How it compares to “just cron”

| | Cron | Airflow |
|---|------|---------|
| Dependencies between jobs | You glue with scripts | Built into the DAG |
| Retries / alerts | DIY | Built-in patterns |
| History per step | Usually log files only | Per-task UI + logs |
| Complexity | Low | Higher (scheduler, DB, UI) |
| Best for | 1–2 isolated jobs | Many related pipelines |

---

## Alternatives (and when to pick them)

### Workflow orchestrators (closest to Airflow)

| Tool | Strengths | Often chosen when |
|------|-----------|-------------------|
| **[Prefect](https://www.prefect.io/)** | Modern Python API, dynamic flows, cloud option | Greenfield Python teams want lighter ops or Prefect Cloud |
| **[Dagster](https://dagster.io/)** | Assets, data-aware lineage, testing | You think in “data assets” not just tasks |
| **[Luigi](https://github.com/spotify/luigi)** (Spotify) | Simpler, older | Legacy stacks already on Luigi |
| **[Argo Workflows](https://argoproj.github.io/workflows/)** | Kubernetes-native YAML workflows | Everything already on K8s |
| **[Temporal](https://temporal.io/)** | Durable long-running workflows, strong retries | Microservices orchestration, sagas, not classic batch ETL |
| **[Kestra](https://kestra.io/)** | YAML flows, plugin ecosystem | Declarative YAML over Python DAGs |
| **AWS Step Functions**, **GCP Workflows**, **Azure Data Factory** | Managed, cloud-integrated | You are all-in on one cloud and want managed orchestration |

**Rule of thumb:** Airflow vs Prefect/Dagster is often a **team preference** (maturity of Airflow, hiring pool, existing Airflow deployment vs wanting asset-centric or simpler local dev).

### Data transformation (complement or partial overlap)

| Tool | Role |
|------|------|
| **[dbt](https://www.getdbt.com/)** | SQL transforms in the warehouse; still needs something to **schedule** dbt runs (often Airflow, Dagster, or CI). |
| **Spark / Flink** | Distributed compute; Airflow often **submits** Spark jobs. |

### CI/CD (different job, sometimes confused)

| Tool | Role |
|------|------|
| **GitHub Actions**, **GitLab CI**, **Jenkins** | Build, test, deploy on git events—not a replacement for nightly ETL, though they can trigger scripts. |

### Streaming (different paradigm)

| Tool | Role |
|------|------|
| **Apache Flink**, **Kafka Streams**, **Spark Streaming** | Continuous event processing, not DAG batch schedules. |

---

## Architecture (mental model)

```text
  airflow/dags/*.py          ← you define workflows (DAGs)
           │
           ▼
  Scheduler + DAG processor  ← parse files, decide what to run
           │
           ▼
  Metadata DB (airflow.db)   ← state: runs, tasks, successes/failures
           │
           ▼
  Executor                   ← runs each task (local, Celery, K8s, …)
           │
           ▼
  Workers / your environment ← bash, Python, DB, APIs
           │
           ▼
  logs/ + Web UI             ← observe and debug
```

In **this workspace**:

- **Executor:** `SequentialExecutor` (one task at a time—fine for learning).
- **DB:** SQLite at `airflow/airflow.db`.
- **DAGs:** only `airflow/dags/` (examples disabled in `airflow.cfg`).

Production setups often use **PostgreSQL/MySQL** for the metadata DB, **Celery or Kubernetes** executors, and secrets from vaults or env—not required to learn the concepts.

---

## Strengths and tradeoffs of Airflow

**Strengths**

- Huge community, docs, and provider packages (AWS, GCP, Snowflake, etc.).
- DAGs as Python—flexible, testable, familiar to data engineers.
- UI and operational patterns are well understood in industry.

**Tradeoffs**

- Operational overhead (scheduler, DB, upgrades).
- DAG authoring has footguns (import time, scheduling semantics)—teams need conventions.
- Dynamic/streaming patterns exist but are not its core strength.

---

## Learning path in this repo

1. Run **`hello_world`** — trigger manually, read task logs in the UI.
2. Add **two tasks** with dependency: `task_a >> task_b`.
3. Change **schedule** (e.g. `@daily`) vs `schedule=None` (manual only).
4. Try a **PythonOperator** alongside **BashOperator**.
5. Read **import errors** in the UI when you break a DAG—common learning step.

Official docs: [https://airflow.apache.org/docs/](https://airflow.apache.org/docs/)

---

## Quick decision checklist

**Choose Airflow if:**  
You have multi-step batch pipelines, need scheduling + observability + DAGs in Git, and accept running the Airflow stack.

**Choose something else if:**  
One cron job → cron; SQL-only warehouse modeling → dbt + light scheduler; K8s-only shop → Argo; event streams → Flink/Kafka; CI-only → GitHub Actions; greenfield Python with less ops → evaluate Prefect or Dagster.

**Use Airflow with other tools:**  
Airflow schedules **dbt**, submits **Spark** jobs, calls APIs, and moves files—it's the **conductor**, not the **orchestra**.