#!/usr/bin/env bash
# Start the trace collector and redeploy the workloads and Airflow on the traced images. Idempotent.
# `make tracing-up` builds the images and passes them in; extra arguments go to `helm upgrade`.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
: "${ELF_IMAGE:?run make tracing-up}" "${DBT_IMAGE:?run make tracing-up}" "${AIRFLOW_IMAGE:?run make tracing-up}"

mkdir -p "$here/spans"
TRACING_UID="$(id -u)" docker compose -f "$here/compose.yaml" up -d

# fake-gcs answers 409 when the bucket exists.
code=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
  -d '{"name":"dbt-results"}' 'http://localhost:4480/storage/v1/b?project=pplk8s')
case "$code" in 200 | 409) ;; *) echo "bucket dbt-results create failed: HTTP $code" >&2; exit 1 ;; esac

"$here/../k8s/workloads-up.sh"
AIRFLOW_IMAGE_BUILD=0 "$here/../helm/airflow/deploy.sh" \
  -f "$here/airflow/values.yaml" --set-file "airflowLocalSettings=$here/airflow/local_settings.py" "$@"
echo "tracing ready: spans land in $here/spans/spans.jsonl"
