# Implementation Guide

The complete how-to, file by file, in the order you should build Frugalia. Every file in the
repository already contains the finished code as a commented-out REFERENCE block; this guide
tells you **what each piece is for, how it works, how to test it and when it is done**.

## How to use this guide

**Recommended order** (each step only needs the steps before it):

```
config → log → models → k8s_client quantities → pricing → safety → prometheus_client
→ server/main → read-only tools → analysis tools → apply_resource_patch → webhook
→ manifests → kagent → automation → CI
```

Infrastructure (M1-M2: lab, Prometheus, OpenCost, demo workloads) comes first in the roadmap
because it needs days to collect metrics. Start the lab, then write Python while it records.

**For every file:**

1. Read the header (WHAT / WHY / HOW / EDGE / TEST) and the section below.
2. **Type the code yourself** (recommended - this is how you learn). Keep the REFERENCE
   markers; write your code between them, replacing the commented lines.
3. Fallback: `uv run python scripts/uncomment_reference.py <file>` (keeps `<file>.bak`).
4. Activate the matching test file the same way and run it:
   `uv run pytest tests/unit/test_pricing.py -q`
5. `uv run ruff check .`, update `docs/PROGRESS.md`, one line in `docs/LEARNING_NOTES.md`.

**Shell scripts:** after activation the `#!/usr/bin/env bash` line is not on line 1 (the header
is above it). Run scripts with `bash script.sh` (as the Makefile does), or move the shebang to
the top if you want `./script.sh`.

---

## Phase A - The lab (M1, M2)

### `infra/k3d-cluster.sh` (M1)
**For:** creating the free lab: 1 server + 3 agents; agents 0-1 = `standard-pool`, agent 2 =
`spot-pool` with labels `cloud.google.com/gke-nodepool=spot-pool`, `cloud.google.com/gke-spot=true`
and taint `cloud.google.com/gke-spot=true:NoSchedule`.
- The script exits early if the cluster exists (idempotent).
- `--k3s-arg "--node-label=...@agent:2"` targets one node; `@agent:0,1` targets two.
- Traefik is disabled so LoadBalancer demos never clash on ports 80/443.

**Test:** `kubectl get nodes -L cloud.google.com/gke-nodepool,cloud.google.com/gke-spot`.
**Done when:** 4 nodes Ready, agent-2 shows spot-pool / true and the taint.
**Mistakes:** forgetting the taint (everything schedules on "spot"); too little Docker memory.

### `kubernetes/namespaces.yaml` (M1)
**For:** namespaces `kagent` and `demo`. **Done when:** `kubectl get ns kagent demo` works.

### `infra/helm-values/kube-prometheus-stack.yaml` (M1)
**For:** Prometheus tuned for k3s - disables etcd/controller-manager/scheduler/proxy scrapes,
retention 7d, picks up rules/ServiceMonitors from any release.
**Test:** Prometheus UI → Status → Targets: kubelet/cAdvisor and kube-state-metrics UP.
**Done when:** `container_cpu_usage_seconds_total{namespace="demo"}` returns data.
**Mistakes:** release name not `prometheus` (all service URLs change).

### `kubernetes/demo-workloads/*.yaml` (M1)
**For:** deliberate waste, each file says which tool should detect it and the expected output:
`checkout` (1 CPU/1Gi idle → rightsizing), `report-worker` (real 20-50% load → moderate
rightsizing), `web-frontend` (+PDB, grace 20s → spot candidate), `old-reports-data` (orphan PVC →
zombie), `legacy-api` (LB without pods → zombie), `no-requests` (no resources → note).
**Done when:** all pods Running except none expected for PVC/LB; PVC is Pending (normal on k3d).

### `scripts/lab-up.sh`, `scripts/lab-down.sh`, `scripts/port-forward.sh` (M1)
- `lab-up.sh`: `require` tools → create cluster → `guard_context` (abort unless
  `k3d-frugalia`) → namespaces → Prometheus → OpenCost → kagent (skippable) → demo workloads.
  `helm upgrade --install` makes re-runs safe.
- `lab-down.sh`: asks for "yes"; reminds you `k3d cluster stop` keeps data.
- `port-forward.sh`: starts all forwards in the background; `trap 'kill 0' EXIT` stops them.

**Done when:** `make lab-up` twice in a row succeeds; `make port-forward` serves :9090.

### `infra/helm-values/opencost.yaml` + `config/pricing.yaml` (M2)
**For:** cost data with custom prices. The two files must hold the same numbers:
CPU 0.031611/core-h, RAM 0.004237/GB-h, spot CPU 0.006655, spot RAM 0.000892, storage
0.04/GB-month (= 0.00005479/GB-h in OpenCost), LB 0.025/h, 730 h/month.
**Test:** `curl "localhost:9003/allocation/compute?window=1d&aggregate=namespace"` shows costs;
`test_pricing.py::test_real_file_matches_lab_prices` passes after activating pricing.yaml.
**Done when:** the OpenCost UI shows non-zero costs for `demo`.
**Mistakes:** storage per month in OpenCost (needs per hour); GiB vs GB.

### `config/queries.yaml` (M2/M4)
**For:** named PromQL templates. Paste each into the Prometheus UI with `ns=demo`, `days=1`.
Explains why placeholders are filled with `str.replace` (PromQL braces break `str.format`).

---

## Phase B - Pure Python core (M3)

### `src/frugalia/config.py`
- **`Settings`** - pydantic-settings class; every field ↔ an env var (upper case). Reads `.env`.
  `protected_namespaces` uses `NoDecode` + a before-validator so `"a,b,c"` works instead of
  JSON. All thresholds (headroom, floors, max_rows, TTL, min saving, min age, throttle limit)
  live here so nothing is hard-coded.
- **`get_settings()`** - `lru_cache(maxsize=1)`; returns one shared instance. Tests change env
  vars and call `get_settings.cache_clear()`.

**Tests:** `tests/unit/test_config.py`. **Done when:** 4 tests pass.
**Mistakes:** forgetting NoDecode; stale cache in tests.

### `src/frugalia/log.py`
- **`setup_logging(level)`** - `logging.basicConfig(force=True)` with a JSON-like format.
- **`get_logger(name)`** - `logging.getLogger(name)`.

Named `log.py` so it never shadows the stdlib `logging`. **Done when:** a log line prints.

### `src/frugalia/core/models.py`
All pydantic models (SRS §7.1). Read each field list carefully - tools, tests and agent prompts
depend on the names. Units: CPU in **cores**, memory in **bytes**, money in **USD/month**.
**Test:** `uv run python -c "from frugalia.core.models import RightsizingRow; print(RightsizingRow.model_json_schema())"`.
**Done when:** every model imports; `test_tool_output_size.py` can build them.

### `src/frugalia/core/k8s_client.py` - part 1: quantities
- **`parse_cpu(q)`** - `"250m"` → 0.25 cores via `kubernetes.utils.parse_quantity`; None → 0.0.
- **`parse_mem(q)`** - `"512Mi"` → 536870912.0 bytes; handles `G` (10^9) and `Gi` (2^30).
- **`fmt_cpu(cores)`** - round **up** to 10m, min 10m. `round(cores*100, 6)` before `ceil`
  avoids float noise (0.15*100 = 15.000000000000002 would become 160m).
- **`fmt_mem(bytes)`** - round **up** to 64Mi steps, min 64Mi (234Mi → 256Mi).
- **`age_days(created)`** - whole days since a timezone-aware timestamp.

**Tests:** `tests/unit/test_quantities.py` (+ activate `tests/conftest.py` now).
**Done when:** all parametrized cases pass, including 0.15 → "150m".

### `src/frugalia/core/pricing.py`
- **`load_prices()`** - cached YAML read.
- **`monthly_cost(cpu, mem_bytes, replicas=1, spot=False)`** - `(cores*cpu_price +
  mem_bytes/1e9*ram_price) * 730 * replicas`, rounded to cents. GB not GiB because OpenCost
  prices RAM per GB. Worked example: 1 core + 1 GB × 2 = **52.34 USD**; spot **11.02**.
- **`pvc_monthly_cost(size)`** - `"5Gi"` → 5.37 GB × 0.04 = **0.21**.
- **`lb_monthly_cost()`** - 0.025 × 730 = **18.25**.

**Tests:** `tests/unit/test_pricing.py`. **Done when:** numbers match exactly.
**Mistakes:** rounding intermediate values; forgetting replicas.

### `src/frugalia/core/safety.py`
- **`ensure_not_protected(ns)`** - `ToolError` for protected namespaces.
- **`change_digest(ns, deployment, patch)`** - SHA-256 of `json.dumps(..., sort_keys=True)`:
  a fingerprint of the exact change, independent of dict order.
- **`make_token(digest, issued=None)`** - `"<unix>.<HMAC-SHA256(secret, unix.digest)[:32]>"`.
  Only the server (which knows `APPROVAL_SECRET`) can mint tokens.
- **`verify_token(token, digest)`** - False for malformed / expired (> TTL) / future /
  wrong digest; `hmac.compare_digest` avoids timing leaks. Never raises.
- **`guard_large_change(...)`** - `ToolError` if memory drops below 25% of today or below floors.
- **`audit_log(entry)`** - appends one JSON line.

**Tests:** `tests/unit/test_safety.py`. **Done when:** all 9+ tests pass.
**Mistakes:** `==` on signatures; hashing without `sort_keys`.

---

## Phase C - Data access and the MCP server (M4)

### `src/frugalia/core/k8s_client.py` - part 2: API helpers
- **`load_kube()`** - in-cluster config, else kubeconfig; module flag `_loaded`; failure only
  logs a warning (so unit tests import fine).
- **`core_api()/apps_api()/policy_api()/discovery_api()`** - call `load_kube()` then return a client.
- **`list_*`** helpers (pods, deployments, pvcs, services, pvs, nodes, pdbs) - `.items` only.
  Tools call these through the module so tests can monkeypatch them.
- **`container_requests(containers)`** - name → (cores, bytes).
- **`deployment_requests(ns)`** - per deployment: replicas, age, pod names (matched by
  `selector_matches`), container requests. One pod listing per call.
- **`mounted_pvcs(ns)`** - set of (namespace, claim) used by any pod.
- **`has_ready_endpoints(ns, svc)`** - EndpointSlices labelled `kubernetes.io/service-name`.
- **`selector_matches(match_labels, labels)`** - subset check; None → False; {} → True.

**Test:** with the lab: `uv run python -c "from frugalia.core import k8s_client as k; print(k.deployment_requests('demo'))"`.

### `src/frugalia/core/prometheus_client.py`
- **`load_queries()`** - cached YAML read.
- **`query(promql)`** - GET `/api/v1/query`, timeout 30, `raise_for_status`, check
  `status == "success"`, retry only `httpx.TransportError` (sleep 2s, 4s).
- **`run_named(name, ns, days)`** - allow-listed name; `ns` must match `^[a-z0-9-]*$`
  (prevents PromQL injection); fill with `str.replace`.

**Test:** with port-forward: `run_named('node_cpu_requested_ratio')` returns 4 samples.

### `src/frugalia/core/opencost_client.py` (optional)
- **`allocation(window, aggregate)`** - `{name: totalCost}`. Verify the path for your version.

### `src/frugalia/core/server.py` and `src/frugalia/main.py`
- `mcp = FastMCP("frugalia")` - one shared instance. FastMCP turns the function name,
  docstring and type hints into the tool name, description and JSON schema.
- `main()` - `setup_logging()`, `import frugalia.tools` (registration side effect),
  `mcp.run(transport="http", host="0.0.0.0", port=8000)`.

**Done when:** `make run-local` starts and an MCP client (MCP Inspector) lists your tools.

### `src/frugalia/tools/__init__.py`
Add one import per tool as you activate it. Tests use `plain(tool)` from conftest because some
FastMCP versions wrap the function in a `FunctionTool` (original in `.fn`).

### Read-only tools (M4)
- **`get_kubernetes_resources(kind, namespace, limit)`** - one tiny row function per kind;
  never `to_dict()`; limit clamped to `max_rows`.
- **`get_prometheus_metrics(query_name, namespace)`** - allow-listed query, NaN dropped, sorted
  desc, max 50, `ValueError` → `ToolError` listing valid names.
- **`check_nodepool_types()`** - group nodes by `cloud.google.com/gke-nodepool` ("default" if
  missing); spot if `cloud.google.com/gke-spot == "true"`.

**Tests:** `test_spot_candidates.py::test_nodepool_summary`, `test_tool_output_size.py`.

---

## Phase D - Analysis tools (M5)

### `src/frugalia/tools/analyze_rightsizing.py`
- **`collapse(samples, pod_to_dep)`** - Prometheus reports per pod; keep the max per
  (deployment, container) because all replicas share one request.
- **`fetch_metrics(...)`** - runs cpu_p95, mem_p99, oom_killed, throttling.
- **`recommend(p95, p99)`** - `max(p95*1.2, 50m)`, `max(p99*1.3, 64Mi)`, rounded up through
  `fmt_*`/`parse_*`.
- **`skip_reason(...)`** - too young, no data, OOMKilled, throttled > 10%.
- **`build_row(...)`** - saving = cost(current) − cost(min(rec, current)); notes for "no
  requests set" and "consider increasing".
- **`analyze_rightsizing(namespace, lookback_days)`** - protected check → data → rows/skipped →
  keep rows with saving ≥ 1 USD **or** a note → sort, cap, total.

**Tests:** `test_rightsizing.py` (checkout 150m/256Mi, **44.21 USD**).
**Done when:** tests pass and, in the lab (≥ 3 days old), checkout is the top row.

### `src/frugalia/tools/detect_zombie_resources.py`
- **`find_unused_pvcs`** - not mounted, ≥ 1 day old, not `frugalia.io/ignore: "true"`, Pending
  included. **`find_idle_loadbalancers`** - type LoadBalancer, no ready endpoints.
  **`find_released_pvs`** - phase Released. Totals + fixed advice ("Frugalia never deletes").

**Tests:** `test_zombies.py` (total **18.89**).

### `src/frugalia/tools/identify_spot_candidates.py`
- Checks: `is_stateless`, replicas ≥ 2, `has_pdb`, `fast_shutdown` (grace ≤ 25 s; unset = 30;
  0 is valid), `not_on_spot`. Saving = on-demand − spot for all replicas, only for candidates.

**Tests:** `test_spot_candidates.py` (web-frontend **9.77 USD**).

### `src/frugalia/tools/check_node_utilization.py`
- Joins `node_cpu_requested_ratio` and `node_mem_requested_ratio` by node; underused if CPU
  ratio < threshold; emptiest first.

**Tests:** `test_node_utilization.py`.

### `src/frugalia/tools/estimate_cost_savings.py`
- Sums `SavingsItem`s per category and in total so the LLM never does arithmetic.

**Tests:** `test_cost_savings.py`.

### `tests/unit/test_tool_output_size.py`
Typical results (10 rows) < 4,000 chars (~1,000 tokens); max results (50 rows) < 24,000
chars. See the SPEC NOTE in the file and the open decision in `docs/PROGRESS.md`.

### `tests/integration/test_k3d_lab.py`
`K3D=1 uv run pytest -m integration -q` once the lab is ≥ 3 days old (or `MIN_AGE_DAYS=0`).

---

## Phase E - Deploy frugalia-mcp (M6)

### `Dockerfile`
python:3.12-slim + uv; dependencies layer first (cache), then code; uid 10001; `CMD python -m
frugalia.main`. **Done when:** `make build import` succeeds.

### `kubernetes/rbac.yaml`
ClusterRole `frugalia-read` (get/list/watch; no secrets), Role `frugalia-patch` (patch
deployments in `demo` only), no delete anywhere; `frugalia-invoker` for jobs/webhook.
**Test:** `make rbac-check` - every line PASS.

### `kubernetes/frugalia-mcp.yaml`
Deployment (env = Settings fields, secret for APPROVAL_SECRET, ConfigMap mounted at
`/app/config`, emptyDir `/data` for the audit log, 100m/256Mi, non-root, TCP readiness) +
Service :8000. **Done when:** pod Ready; port-forward :8000 and list tools.

### `kubernetes/secrets.example.yaml`
Documentation only - create real secrets with the `kubectl create secret` commands in its header.

---

## Phase F - kagent, models, agents, the write path (M7)

### `kubernetes/model-configs.yaml`
`gemini-free` (Gemini), `groq-free` (OpenAI provider + Groq base URL), `ollama-local` (host
`host.k3d.internal:11434`). Replace model names with currently free tool-calling models.

### `kubernetes/remote-mcp-servers.yaml`
frugalia-mcp (`.../mcp`, STREAMABLE_HTTP), opencost-mcp (:8081, verify path), slack-mcp.
**Test:** `kubectl get remotemcpservers -n kagent -o yaml` lists discovered tools.

### `kubernetes/agents/*.yaml`
One agent per workflow with a tiny tool list. Read every system prompt: one workflow only,
evidence from tools, never invent numbers, label estimates, summary + table + skipped,
reporters never change anything, operator only sends `approval_token` after explicit approval.

### `src/frugalia/tools/apply_resource_patch.py`
- **`build_patch`** - strategic merge patch (containers merged by `name`); requests cpu+memory,
  limits memory = request (no CPU limit).
- **`current_resources`** - before-state; `ToolError` if the container does not exist.
- **`check_quantities`** - bad strings → `ToolError`.
- **`apply_resource_patch(...)`** - protected check → digest → before → guard → no token: API
  dry run (`dry_run="All"`) + token; token: verify → real patch → audit → applied.
- Read the three explanations in the header: token bound to the change, RBAC as second barrier,
  and the honest limitation (the model sees the token → ADR-004).

**Tests:** `test_apply_patch.py`. **Done when:** tests pass and, in the kagent UI, the operator
shows a diff, waits for "yes", applies, and `audit.jsonl` (in the pod's /data) has one line.

### `tests/evals/*` and `scripts/compare-models.sh`
Run sparingly (free-tier quota). Record results in `docs/MODEL_COMPARISON.md`.

---

## Phase G - Automation (M8)

### `kagent-cmd/Dockerfile` + `kubernetes/cronjobs/*.yaml`
Image with only the kagent CLI (`ENTRYPOINT ["kagent"]`); CronJobs at 20/21/22/23 h
Asia/Kolkata, Forbid, 600 s start deadline, 1 retry, 30 min limit, 1-day TTL. Verify CLI flags
and the controller URL env var.
**Test:** `kubectl create job -n kagent --from=cronjob/frugalia-rightsizing-audit manual-rs-1`.

### `webhook/models.py`, `webhook/agent_invoker.py`, `webhook/main.py`, `webhook/Dockerfile`
- `Alert`, `AlertmanagerPayload` - only fields we use.
- `build_task` - workflow → agent; summary cut to 200 chars and marked as data.
- `seen_recently` - 6 h in-memory dedupe (single replica!).
- `invoke_agent` - `subprocess.run([...])` (no shell), retries only on 429 (30 s, 60 s).
- `POST /alerts` (202) schedules `BackgroundTasks`; `GET /healthz`.

**Tests:** `test_webhook.py`.

### `kubernetes/prometheus-alerts/*.yaml`, `kubernetes/webhook/deployment.yaml`, `kubernetes/slack-mcp.yaml`
Recording rule + 2 alerts with `frugalia_workflow`; AlertManager routes them to
`alert-webhook:8080/alerts` (repeat 24 h); webhook Deployment (1 replica); Slack MCP server
(follow its README for image/env).
**Done when:** a temporary `for: 5m` alert produces one Slack report (then restore `for:`).

---

## Phase H - CI (M9) and polish (M10)

### `github-workflows-reference/*.yaml`
`ci.yaml` (uv, ruff, mypy, unit tests, no keys), `manifests.yaml` (kubeconform,
`-ignore-missing-schemas`), `security.yaml` (Trivy fs: vuln, secret, misconfig; pinned action),
`release.yaml` (tags → ghcr.io with `GITHUB_TOKEN`). Activate, then move to `.github/workflows/`.

### `Makefile`
Activate early (M1) if you like short commands; check recipe lines start with a real TAB.

### M10
Real results in README (screenshots of a Slack report, a savings table), a short demo video,
final `/free-tier-check`.
