"""Hand the running task's trace to every pod it starts, so that work inside the pod joins the trace."""


def pod_mutation_hook(pod):
    import os

    from kubernetes.client import V1EnvVar
    from opentelemetry.propagate import inject

    carrier = {}
    inject(carrier)
    if not carrier:
        return
    extra = {key.upper(): value for key, value in carrier.items()}
    extra["OTEL_EXPORTER_OTLP_ENDPOINT"] = os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"]
    for container in pod.spec.containers:
        container.env = [*(container.env or []), *(V1EnvVar(name=k, value=v) for k, v in extra.items())]
