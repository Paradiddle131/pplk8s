"""The hook in platform/tracing that hands a task's trace to the pods it starts."""

import importlib.util
from pathlib import Path

from kubernetes.client import V1Container, V1EnvVar, V1ObjectMeta, V1Pod, V1PodSpec
from opentelemetry import trace
from opentelemetry.trace import NonRecordingSpan, SpanContext, TraceFlags

SETTINGS = Path(__file__).resolve().parents[2] / "platform/tracing/airflow/local_settings.py"


def mutated_env() -> dict[str, str]:
    spec = importlib.util.spec_from_file_location("local_settings", SETTINGS)
    settings = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(settings)
    container = V1Container(name="base", env=[V1EnvVar(name="DBT_TARGET", value="dev")])
    pod = V1Pod(metadata=V1ObjectMeta(name="dbt"), spec=V1PodSpec(containers=[container]))
    settings.pod_mutation_hook(pod)
    return {e.name: e.value for e in pod.spec.containers[0].env}


def test_a_pod_joins_the_trace_of_the_task_that_starts_it(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel:4318")
    span = NonRecordingSpan(SpanContext(1, 2, is_remote=False, trace_flags=TraceFlags(1)))
    with trace.use_span(span):
        env = mutated_env()
    assert env["TRACEPARENT"] == f"00-{1:032x}-{2:016x}-01"
    assert env["DBT_TARGET"] == "dev"


def test_a_pod_started_outside_a_trace_is_left_alone():
    assert mutated_env() == {"DBT_TARGET": "dev"}
