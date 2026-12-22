"""Send dbt's own spans and its queries to OpenTelemetry, inside the trace of the task that started this pod.

dbt has spans for every node since 1.12, behind a flag, but leaves the exporter and the parent to its caller.
Loaded at interpreter start (trace_dbt.pth), so it also covers scripts that run beside dbt in the same image.
"""

import atexit
import os
import sys
import time

BEGAN = time.time_ns()  # Loading the tracing library takes seconds on a small pod.


def start():
    if len(sys.orig_argv) < 2 or sys.orig_argv[1].startswith("-") or "TRACEPARENT" not in os.environ:
        return  # A helper process, or nobody to report to.
    command = [os.path.basename(sys.orig_argv[1]), *sys.orig_argv[2:]]
    from opentelemetry import context, trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
    from opentelemetry.propagate import extract
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    os.environ.setdefault("DBT_ENGINE_SNOWFLAKE_PROJECTS_OTEL", "true")
    provider = TracerProvider(resource=Resource.create({"k8s.pod.name": os.environ.get("HOSTNAME", "")}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(), schedule_delay_millis=1000))
    trace.set_tracer_provider(provider)
    Psycopg2Instrumentor().instrument()
    parent = extract({key.lower(): os.environ[key] for key in ("TRACEPARENT", "TRACESTATE") if key in os.environ})
    # dbt's own first span starts after it has parsed the project, so the process gets one too.
    process = trace.get_tracer(__name__).start_span(
        " ".join(command[:2]),
        context=parent,
        start_time=BEGAN,
        attributes={"process.command_args": command, "process.pid": os.getpid()},
    )
    context.attach(trace.set_span_in_context(process, parent))

    def stop():
        process.end()
        provider.shutdown()

    atexit.register(stop)


start()
