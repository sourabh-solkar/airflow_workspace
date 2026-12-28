"""
Skeleton DAG for warehouse order orchestration.

Wire tasks to your WMS API / ROS bridge as you build the stack.
See sdf/WAREHOUSE.md for the Gazebo layout and zones.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator


def ingest_orders(**_context):
    """Placeholder: load orders from DB/CSV/API."""
    print("INGEST: fetch open customer orders")


def assign_picks(**_context):
    """Placeholder: map order lines → rack locations (WMS)."""
    print("ASSIGN: SKU → aisle / rack / level")


def dispatch_robot_tasks(**_context):
    """Placeholder: publish goals to AMR fleet (ROS/MQTT)."""
    print("DISPATCH: goals to zone_staging_pick → rack → zone_staging_pack")


def confirm_shipment(**_context):
    """Placeholder: close order, update inventory."""
    print("CONFIRM: outbound staging / dock")


default_args = {
    "owner": "warehouse",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="warehouse_order_flow",
    description="End-to-end warehouse order pipeline (skeleton)",
    default_args=default_args,
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["warehouse", "wms", "sourabh"],
) as dag:
    start = EmptyOperator(task_id="start")

    ingest = PythonOperator(task_id="ingest_orders", python_callable=ingest_orders)
    assign = PythonOperator(task_id="assign_pick_tasks", python_callable=assign_picks)
    amr_mission = BashOperator(
        task_id="amr_pick_and_place",
        bash_command=(
            "cd /home/sourabh/airflow_workspace/warehouse && "
            "python3 pick_place_controller.py --payload inv_0"
        ),
    )

    dispatch = PythonOperator(task_id="dispatch_amr_plan", python_callable=dispatch_robot_tasks)

    confirm = PythonOperator(task_id="confirm_shipment", python_callable=confirm_shipment)
    end = EmptyOperator(task_id="end")

    start >> ingest >> assign >> dispatch >> amr_mission >> confirm >> end