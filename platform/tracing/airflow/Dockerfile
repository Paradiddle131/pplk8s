# The Airflow image plus spans for a task's HTTP calls and queries.
# The instrumentation follows the OpenTelemetry version Airflow's constraints picked.
ARG BASE
FROM ${BASE}
RUN --mount=type=secret,id=build_ca,mode=0444 \
    if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi \
 && version=$(python -c 'from importlib.metadata import version; print(version("opentelemetry-semantic-conventions"))') \
 && pip install --no-cache-dir "opentelemetry-instrumentation-requests==$version" "opentelemetry-instrumentation-psycopg==$version" \
 && pip check
COPY trace_calls.py /opt/airflow/plugins/trace_calls.py
