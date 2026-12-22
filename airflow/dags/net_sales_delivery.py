"""Airflow DAG that delivers finance's daily net sales as a file: waits for ``finance.exposed`` in
the readiness ledger, then writes the day's rows of ``exposed.net_sales_daily`` as CSV to the
``deliveries`` bucket, where the accountant's side picks it up.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from airflow.providers.google.cloud.transfers.postgres_to_gcs import PostgresToGCSOperator
from airflow.sdk import dag, get_current_context, task
from pplk8s.context import run_interval
from pplk8s.sensors import ReadinessSensor


@dag(
    dag_id="net_sales_delivery",
    schedule="@daily",
    start_date=datetime(2026, 10, 1, tzinfo=UTC),
    catchup=False,
    max_active_runs=4,
    tags=["finance", "delivery"],
    default_args={"owner": "data-platform", "retries": 2, "retry_delay": timedelta(seconds=15)},
    doc_md=__doc__,
)
def net_sales_delivery():
    @task(multiple_outputs=True)
    def resolve_context() -> dict[str, str]:
        start, end = run_interval(get_current_context())
        return {
            "interval_start": start.isoformat(),
            "interval_end": end.isoformat(),
            "day": start.date().isoformat(),
        }

    ctx = resolve_context()
    ready = ReadinessSensor(
        task_id="wait_finance_exposed",
        product="finance.exposed",
        interval_start=ctx["interval_start"],
        interval_end=ctx["interval_end"],
        poll_interval=15,
        timeout=timedelta(hours=6),
    )
    ready >> PostgresToGCSOperator(
        task_id="deliver_net_sales",
        postgres_conn_id="warehouse",
        gcp_conn_id="gcs_logs",
        sql="select * from exposed.net_sales_daily where order_date = %(day)s",
        parameters={"day": ctx["day"]},
        bucket="deliveries",
        filename=f"finance/net_sales/{ctx['day']}.csv",
        export_format="csv",
        write_on_empty=True,
    )


net_sales_delivery()
