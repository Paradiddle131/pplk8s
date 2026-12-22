"""EL Factory's app with tracing: each request joins the caller's trace and says what it loaded."""

import logging

from el_factory.app import create_app_from_env
from flask import request
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

log = logging.getLogger(__name__)
DESCRIBED = ("source", "entity", "object", "rows", "pages", "error")


def create_app():
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    app = create_app_from_env()  # Before the next line, so its own start-up queries make no traces.
    PsycopgInstrumentor().instrument()
    RequestsInstrumentor().instrument(request_hook=_sent, response_hook=_received)
    FlaskInstrumentor().instrument_app(app, excluded_urls="healthz")
    app.after_request(_describe)
    return app


def _describe(response):
    try:
        for body in (request.get_json(silent=True), response.get_json(silent=True)):
            if isinstance(body, dict):  # The catalog answers with a list.
                known = {key: body[key] for key in DESCRIBED if body.get(key) is not None}
                trace.get_current_span().set_attributes(known)
    except Exception:  # A request must never fail because of its trace.
        log.exception("could not describe the request")
    return response


def _sent(span, sent):
    if sent.body and hasattr(sent.body, "__len__"):
        span.set_attribute("http.request.body.size", len(sent.body))


def _received(span, sent, response):
    if size := response.headers.get("Content-Length"):
        span.set_attribute("http.response.body.size", int(size))
