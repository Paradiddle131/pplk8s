# The EL Factory image plus a span for every request, its queries and its calls to the source and the bucket.
ARG BASE
FROM ghcr.io/astral-sh/uv:0.11.7 AS uv
FROM ${BASE}
USER root
COPY --from=uv /uv /usr/local/bin/uv
RUN --mount=type=secret,id=build_ca \
    if [ -f /run/secrets/build_ca ]; then export SSL_CERT_FILE=/run/secrets/build_ca; fi \
 && uv pip install --python /app/.venv/bin/python \
      opentelemetry-sdk==1.46.2 opentelemetry-exporter-otlp-proto-http==1.46.2 \
      opentelemetry-instrumentation-flask==0.67b2 opentelemetry-instrumentation-psycopg==0.67b2 \
      opentelemetry-instrumentation-requests==0.67b2
COPY traced_app.py /app/.venv/lib/python3.13/site-packages/traced_app.py
ENV OTEL_SERVICE_NAME=el-factory OTEL_EXPORTER_OTLP_ENDPOINT=http://otel:4318
USER 10001
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT} --workers 2 --worker-class gthread --threads 8 --no-control-socket --access-logfile - 'traced_app:create_app()'"]
