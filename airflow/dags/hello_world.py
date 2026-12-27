from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

default_args = {
    "owner": "loonycorn",
}

with DAG(
    dag_id="hello_world",
    description="Our first DAG with Airflow",
    default_args=default_args,
    start_date=days_ago(1),
    schedule=None,
    catchup=False,
    tags=["sourabh"]
) as dag:

    BashOperator(
        task_id="hello_world",
        bash_command='echo "Hello, World!"',
    )