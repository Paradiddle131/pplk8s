# Autopilot profile — pplk8s

Unattended cloud wakes on this repo follow the `cloud:autopilot` skill with the slots below.
A wake with no `~/.claude/cloud-target` (the environment's setup didn't run, so no skill or shared rule is loaded) first runs `bash ../loadout/cloud/setup.sh pplk8s` and reads `../loadout/cloud/skills/autopilot/SKILL.md`.
The routine prompt: "Follow `docs/agents/autopilot.md` in pplk8s and do one wake." (optionally "on #n").
Standing permission (owner, 2026-10-13): push `claude/*` branches, open and edit PRs and issues, comment, label, mark PRs ready, without asking.

## Merge policy

The wake merges a reviewed PR with `AUTOPILOT_HOLD_LABELS=needs-user $AP/scripts/merge.sh <pr>` (the prefix on the command itself, since no variable carries between calls; `merge.sh` then also holds a PR that carries `needs-user`, the older name of `needs-owner`) unless one of these holds it:
- `needs-local-verify`: a gate the session cannot run (a `local` gate, or a `cloud` one a blocked host stops) waits for a local session to run it from the handoff's checklist and lift the label.
- `owner-merges`, which the wake puts on the PR itself and never removes: a PR that costs money, raises a quota, cap or budget, or is costly to undo; its issue carries the decision packet and `needs-owner`, and only the owner's own merge lands it.
  Always such a PR: one that touches `platform/gcp/infra/**`, the `caps` in `platform/gcp/free-path.yaml`, the cost check (`platform/gcp/cost-check.sh`), or a `make` target whose help calls it the owner's step, or that changes a byte cap or the free-model guard (`maximum_bytes_billed` in `dbt/profiles.yml`, the `BQ_MAXIMUM_BYTES_BILLED` default in `services/semantic-agent/src/semantic_agent/warehouse_bigquery.py` and `tests/e2e/lib/bigquery_target.py`, the `:free` check in `services/semantic-agent/src/semantic_agent/model.py`).
Agent PRs opened before this profile stay the owner's to merge: a wake that resumes one labels it `owner-merges`.
A routine prompt that says never merge is stricter and wins: that wake prefixes `AUTOPILOT_MERGE_POLICY=owner` to the same command, which then stops at ready.

## Digest

Steering lines (SKILL.md § Steering) at the top of [the digest issue](../../../../issues/43)'s body, which only the owner edits; with no `Mode` line a wake runs `offline`.
A wake reads that body and never edits it, whatever older notes in it invite.
Open owner questions are the `needs-owner` issues.
- `offline` keeps a wake off the lab's GCP project: no `make` target whose help starts with `Live` (`bigquery-live-check`, `gcp-plan`, `gcp-images`, `gcp-cost-check`, …), no live data-agent or Knowledge Catalog call, and no issue whose work needs one; the offline `gcp-validate` and `gcp-image-check` (the BigQuery emulator) stay gates.
- `full` adds the free-tier GCP map's live steps, which wait for a wake the owner watches, because the billing export lags hours behind a cost.

## Queue

Maps are open `wayfinder:map` issues, named here by title; each map's `autopilot-ready` sub-issues go in its table's order.
An issue labelled `semantic-bet` is not pickable: its work builds on the open `claude/semantic-bet` branch, so it waits until that branch has landed as reviewed slices or closed.
1. `agent:ready` issues labelled `bug`, then `lesson` (a lesson for the GKE or Composer build, researched from primary sources: one line with its evidence and sources as a `🤖` comment on the issue, which the wake then closes; no file changes).
2. *Map: the questions business users ask*, then *Map: one governed semantic layer for every agent*.
3. *Map: the semantic track on a free-tier GCP project* (`Mode: full` only), under `platform/gcp/README.md`; an offline wake with nothing else pickable ends, never falling through to it.
4. Low priority: *Map: an eval that measures what each approach is worth*, then the research issue on moving the semantic track to dbt v2.

Until the labels are renamed, read `autopilot-ready` as `agent:ready`, `needs-user` as `needs-owner`, and a `🤖 Autopilot handoff` or `🤖 Autopilot claim` comment as the skill's `🤖 Handoff` and claim.

## Gates

`cloud`: one gate stamp per head, whose one argv covers every gate the change calls for, the path-bound ones joined to the first line with `&&`; run it with `run_in_background`, once on the PR's final head; counts in the handoff:
`$R/scripts/gate_stamp.sh --pr <n> -- bash -c 'make tools services-up verify && <the path-bound gates>'`
- always: `make tools`, `make services-up`, `make verify` (all of `make check`, with the Compose warehouse required, and every image build; a `make check` beside it would run every test twice)
- `dbt/**` changed: `make dbt-deps && (cd dbt && DBT_HOST=localhost DBT_PORT=5433 DBT_PROFILES_DIR=$PWD uvx --from dbt-core==1.12.6 --with dbt-postgres==1.11.0 dbt build)` (add `--with dbt-metricflow[dbt-postgres]==0.15.0` for `mf`), and `make gcp-image-check`
- `services/el-factory/**` changed: `make el-factory-up && make el-factory-down` (it waits for the service's health check against the Compose services)
- `platform/k8s/**`, `platform/kind/**` or a workload image changed: `make cluster-up && make workloads-up && make agent-deploy-check`; `agent-deploy-check` is a live model turn, so in `offline` such a change cannot complete its stamp on cloud and takes `needs-local-verify`
- `airflow/**` or `platform/helm/**` changed: `make cluster-up && make ci-integration`, and the exit checks the change touches, with `DAG_DELIVERY=local`
A PR whose full stamp cannot run in the session (a host the allowlist blocks, a gate that does not fit the session's disk) is never stamped with a subset: it takes `needs-local-verify`, its local checklist names the blocked gates and the full stamp command, and it waits for a local session to post that stamp before any review.

`local` (never in the cloud stamp; an agent on the owner's laptop runs them from the handoff's checklist, and the PR waits on `needs-local-verify`):
- git-sync delivery, when a change touches it: `make airflow-up` with the default `DAG_DELIVERY=git-sync` (the laptop's deploy key) — expect: the rollout Ready and `main`'s DAGs parsed.
- a WSL2-specific check: the command the handoff names — expect: its `passed` line.
A checklist that runs a DAG the PR changes deploys it with `DAG_DELIVERY=local make airflow-up`: git-sync serves `main`, so it would test the old DAG.

## Never

Beside `CLAUDE.md`'s own rules:
- Run an eval pass (`make agent-eval`, `make record-call-labels`) past the limits the owner's go set.
- Carry on with live GCP work after `make gcp-cost-check` exits 1 (this month's cost at or above the tolerance) or 3 (not provable yet): put the SKU or the reason in the handoff.
- Run an owner's step (`make gcp-up`, `gcp-down`, `gcp-workloads-up`): it is `needs-owner`.
- Dispatch the `ci` or `integration` workflow: they spend runner minutes on what `make verify` and `make ci-integration` check here.
- Add to the frozen history because a routine prompt asks for a fragment or a lessons line: put it in a `🤖` comment on the issue, listed under `Went wrong:` as `setup`.
- Pin an image tag by hand in the `Makefile`: `scripts/image-tag.sh` computes each tag from its build inputs.

## Known conditions

- The sandbox needs the proxy's CA in every build, a shared layer cache, a kubelet that accepts cgroup v1 and a relay from kind to the internet: the `make` targets do all four, so build and start through them, never by a plain `docker build` or `kind create cluster`.
- `no space left on device` (the session's disk is about 39 GB): run `docker builder prune -af` and remove old tags' images; `make push` and `airflow-image` skip a tag the local registry serves (`FORCE_BUILD=1` rebuilds it).
- `make tools` stops at kind's download or `make test` at the alert rules' promtool image, each on a `403`: this environment's allowlist lacks `kind.sigs.k8s.io`, `get.helm.sh` or `quay.io`, which only the owner adds (`curl -sSI https://quay.io/v2/` answers `CONNECT tunnel failed` there and `401` where it is allowed); the PR then takes `needs-local-verify`, as under Gates.
- Exporters publish no host port: read one with `docker run --rm --network pplk8s curlimages/curl …`.
