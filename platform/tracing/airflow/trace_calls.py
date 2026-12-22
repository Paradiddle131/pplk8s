"""Trace the HTTP calls and queries a task makes. Only inside tasks: the scheduler's own queries would drown them."""

import sys

from airflow.listeners import hookimpl
from airflow.plugins_manager import AirflowPlugin


@hookimpl
def on_task_instance_running(previous_state, task_instance):
    from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor

    RequestsInstrumentor().instrument(request_hook=_sent, response_hook=_received)
    PsycopgInstrumentor().instrument()


def _sent(span, sent):
    if size := sent.headers.get("Content-Length"):
        span.set_attribute("http.request.body.size", int(size))


def _received(span, sent, response):
    if size := response.headers.get("Content-Length"):
        span.set_attribute("http.response.body.size", int(size))


class TraceCalls(AirflowPlugin):
    name = "trace_calls"
    listeners = [sys.modules[__name__]]
