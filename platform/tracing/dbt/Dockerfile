# The dbt image plus dbt's own spans, its queries, and its results kept after the pod is gone.
ARG BASE
FROM ${BASE}
USER root
RUN --mount=type=secret,id=build_ca \
    if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi \
 && pip install opentelemetry-sdk==1.46.2 opentelemetry-exporter-otlp-proto-http==1.46.2 \
      opentelemetry-instrumentation-psycopg2==0.67b2 \
 && pip check
COPY trace_dbt.py keep_results.py /usr/local/lib/python3.13/site-packages/
RUN echo "import trace_dbt" > /usr/local/lib/python3.13/site-packages/trace_dbt.pth
# A collector that is down may hold up the end of a build by two seconds, not by its default ten.
ENV OTEL_SERVICE_NAME=dbt OTEL_EXPORTER_OTLP_TIMEOUT=2
USER 10001
ENTRYPOINT ["python", "-m", "keep_results"]
