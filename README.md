<img src="assets/icon.svg" width="64" height="64" alt="">

# pplk8s

Apache Airflow 3 on Kubernetes, orchestrating a GCP-style ELT platform on one machine.
Every managed GCP service has a local stand-in; all data is public or synthetic.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/platform-dark.png">
    <img width="1200" alt="The whole lab. GitHub syncs the DAGs into the airflow namespace of one kind cluster, where a scheduler pair, a triggerer pair, Celery workers scaled by KEDA, the api-server and the dag-processor run the pipelines, and PgBouncer leads to the metadata DB outside the cluster. In the workloads namespace, the Cloud Run stand-ins: the event adapter turns object events from Pub/Sub into DAG runs, EL Factory stages files in object storage and loads ds_source, and dbt job pods build the warehouse's layers from bronze to exposed, each hop checked. The dbt project is in both the dbt and the agent images: the semantic agent pod's initContainer parses it into the catalog, the LlmAgent asks the model for a tool, its metric tools query MetricFlow as agent_metrics and quote freshness from the readiness ledger, and every result passes the audit gate into ops.agent_queries. Monitoring holds Prometheus, Alertmanager, alert rules and Grafana; the eval scores the agent against a text-to-SQL baseline that reads gold and exposed as agent_sql; an analyst asks the agent" src="assets/platform.png">
</picture>

Its source, with a switch to the GCP names, is [`assets/platform.html`](assets/platform.html); the semantic agent's code is drawn one level down, in [its README](services/semantic-agent/README.md#how-it-is-built).

## Second track: a semantic layer and a metrics agent

A dbt semantic layer over the same warehouse, queried by an ADK agent through metrics instead of SQL.
Every calculated field is defined once, every answer carries its freshness, and the same YAML feeds BigQuery's descriptions, catalog and data agent.

It is drawn with the rest of the lab in the picture at the top of this page: the dbt project in both images, the agent pod in `workloads`, and the warehouse's semantic layer and read-only regions.

| Here | On GCP |
|---|---|
| Postgres warehouse; the BigQuery emulator builds and queries the same models and metrics | BigQuery |
| ADK agent in the `workloads` namespace, MetricFlow as its query path | Cloud Run, `DataAgentToolset` on a BigQuery data agent |
| Warehouse comments from `persist_docs`, `semantic.metrics` and `semantic.glossary` | Table and column descriptions, Knowledge Catalog |
| OpenRouter free model; sessions in the metadata DB | Gemini; Firestore |
| Prometheus and Alertmanager | Cloud Monitoring |

The plan, decisions and evidence are in [`semantic/PLAN.md`](semantic/PLAN.md) and the full mapping in [`docs/semantic-layer-on-bigquery.md`](docs/semantic-layer-on-bigquery.md).
The architecture a BigQuery team can adopt from it, with a picture of the GCP target, is one page: [`docs/target-architecture.md`](docs/target-architecture.md).
One level down, the agent's code and what it reuses from ADK, MetricFlow and dbt is drawn in [the semantic agent's README](services/semantic-agent/README.md#how-it-is-built).
Everything else on this page is the Airflow lab.

## Design

- **Airflow orchestrates, never processes.** Extraction runs in EL Factory, transformation in dbt; DAGs pass only identifiers and status.
- **One seam.** DAGs reach workloads only through `airflow/include/pplk8s/`, so swapping a stand-in for the real GCP operator never touches a DAG.
- **Managed services stay outside the cluster**, as they do on GCP.
- **Re-runs are safe.** Every load is idempotent; Airflow is the single retry owner.

| Here | On GCP |
|---|---|
| kind, 1 control plane + 2 workers | GKE |
| EL Factory (Flask Deployment) | Cloud Run service |
| dbt pod via `KubernetesPodOperator` | Cloud Run Job |
| Postgres warehouse | BigQuery |
| Postgres metadata DB behind PgBouncer | Cloud SQL |
| fake-gcs | Cloud Storage |
| Pub/Sub emulator | Pub/Sub |

## Pipelines

| DAG | Trigger | Does |
|---|---|---|
| `sales_elt` | `@daily` | Extract → load → dbt bronze, silver, gold, exposed |
| `returns_file_arrival` | File event (Pub/Sub → event adapter) | One file → exactly one run |
| `finance_daily` | `@daily`, defers on upstream readiness | Joins sales and returns once both are ready |
| `tlc_monthly` | Monthly, backfillable | NYC TLC trip files, resumed chunk by chunk, built month by month |

## Stack

| Layer | Components |
|---|---|
| Orchestration | Airflow 3.3.1, official Helm chart 1.22, CeleryExecutor, 2 schedulers, 2 triggerers, git-sync DAGs, remote logs |
| Scaling | KEDA 2.21: Celery workers 1–4 |
| Transformation | dbt-core 1.12, medallion layers + `ops` readiness ledger |
| Observability | kube-prometheus-stack, StatsD and SQL exporters, ~30 alert rules, Grafana dashboard |
| Platform | Kubernetes 1.36 (kind), local registry, Docker Compose for the out-of-cluster services |

<img width="1929" alt="k9s: all pods running across the airflow, keda, monitoring and workloads namespaces" src="https://github.com/user-attachments/assets/c9603099-4f1d-47b8-adfe-a0ff00d8fff2" />

## Prerequisites

- Linux or WSL2 with Docker, at least 8 CPUs and 16 GiB.
- `make`, `curl`, `jq`, [`uv`](https://docs.astral.sh/uv/); `~/.local/bin` on `PATH`.
- A read-only deploy key at `~/.ssh/pplk8s-deploy` for git-sync, or `DAG_DELIVERY=local`.

## Quick start

```bash
make tools              # pinned kind, kubectl, helm, k9s
make cluster-up         # kind cluster + registry on localhost:5001
make workloads-up       # out-of-cluster services, images, EL Factory, event adapter
make airflow-up         # Airflow + KEDA
make observability-up   # Prometheus, Alertmanager, Grafana

make airflow-ui         # http://localhost:8080  admin/admin
make grafana-ui         # http://localhost:3000  admin/admin

make cluster-down services-down
```

## Checks

| Command | Verifies |
|---|---|
| `make test` | Unit tests, DAG import, linters, alert-rule tests; no cluster |
| `make check` | `lint` + `test` with the Compose warehouse required; run on every change (GitHub Actions only comments on what a dbt change breaks) |
| `make verify` | `check` + every image build; the merge gate |
| `make phase4-check` | `sales_elt` end to end, idempotent re-runs, retry drills |
| `make phase5-check` | File event → one run, redelivery is a no-op |
| `make phase6-check` | Dashboards, KEDA scale-out/in, every failure drill |
| `make phase8-check` | `tlc_monthly` scheduled and backfilled months reconcile |

`make help` lists every target.

## Layout

| Path | Holds |
|---|---|
| `airflow/` | DAGs, the workload seam, Airflow image, tests |
| `services/el-factory/` | Extraction service |
| `services/event-adapter/` | Pub/Sub → Airflow REST, exactly once |
| `dbt/` | dbt project and image |
| `platform/` | kind, Compose, Helm values, workloads manifests, KEDA, monitoring, tracing |
| [`platform/gcp/`](platform/gcp/README.md) | The semantic track's real GCP project at $0.00: the free-path allowlist, the OpenTofu root, the kill switch, the cost check |
| `tests/` | End-to-end checks and alert-rule tests |
| `docs/` | [Runbook](docs/runbook.md), [event path](docs/events.md), [executors](docs/executors.md), [target architecture](docs/target-architecture.md) |
| [`PLAN.md`](PLAN.md) | Architecture decisions and version pins |
