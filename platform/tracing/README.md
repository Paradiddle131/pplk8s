# Tracing

One trace follows a run through every system: Airflow's tasks and waits, EL Factory's requests and loads, dbt's pods, models, tests and queries, and the file that finance delivers.

`make tracing-up` builds a thin layer over the normal images, starts an OpenTelemetry collector outside the cluster and redeploys.
Spans land in `spans/spans.jsonl`, one OTLP document per line.
`make tracing-down workloads-up airflow-up` goes back to the normal images.
Nothing outside this folder imports it, so a deploy without it is unchanged.

## How the trace stays in one piece

- Airflow traces its runs, tasks, tries and deferrals itself; `airflow/values.yaml` switches that on.
- `airflow/trace_calls.py` adds a task's own HTTP calls and queries, and the HTTP headers carry the trace into EL Factory.
- `airflow/local_settings.py` puts the trace in the environment of every pod a task starts.
- `dbt/trace_dbt.py` picks it up there and switches on dbt's own spans, which dbt has but does not export.
- `dbt/keep_results.py` copies `run_results.json` to the `dbt-results` bucket, because the pod and its files are deleted.

## What to know

- A span is sent when it ends: a run in progress shows its finished tasks only, and a killed process loses the spans it had open.
  Kubernetes knows how a pod ended, and Airflow's API knows the state, so read those beside the spans.
- Tracing must never fail the work: exports run in the background, and `traced_app.py` catches its own errors.
- Tracing adds about one second to a dbt step of 22 seconds on half a CPU.
- On GCP the collector's exporter changes to Cloud Trace.
  Whether Cloud Composer lets Airflow send its own spans is an open question; its documentation doesn't mention them.
