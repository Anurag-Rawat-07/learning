# Architecture

## Components

| Component | Where | Role |
|---|---|---|
| k3d cluster `frugalia` | Docker on the laptop | 1 server, agents 0-1 `standard-pool`, agent 2 `spot-pool` (labels + `NoSchedule` taint) |
| kube-prometheus-stack | ns `monitoring`, release `prometheus` | metrics (cAdvisor, kube-state-metrics), alert rules, AlertManager |
| OpenCost | ns `opencost` | cost allocation with custom (lab) prices; MCP server on :8081 |
| kagent | ns `kagent` | runs Agents (CRDs, `kagent.dev/v1alpha2`), UI, CLI |
| ModelConfigs | ns `kagent` | `gemini-free`, `groq-free`, `ollama-local` |
| frugalia-mcp | ns `kagent`, :8000/mcp | our FastMCP server, 9 deterministic tools |
| alert-webhook | ns `kagent`, :8080 | AlertManager → `kagent invoke` |
| CronJobs + kagent-cmd | ns `kagent` | nightly agent runs (20-23 h IST) |
| slack-mcp | ns `kagent` | posts reports to a free Slack workspace |
| demo workloads | ns `demo` | deliberate waste to detect |

### The nine tools

| Tool | Writes? | Used by |
|---|---|---|
| get_kubernetes_resources | no | interactive |
| get_prometheus_metrics | no | interactive |
| analyze_rightsizing | no | rightsizing, operator |
| detect_zombie_resources | no | zombies |
| identify_spot_candidates | no | spot |
| check_nodepool_types | no | spot, binpacking |
| check_node_utilization | no | binpacking |
| estimate_cost_savings | no | all reporters |
| apply_resource_patch | **yes** (patch only, two-phase) | operator only |

## Diagram

```
 ┌──────────── laptop ────────────────────────────────────────────────────────────────────┐
 │  Ollama :11434 (optional)          Browser: kagent UI / Prometheus / OpenCost UI        │
 │        ▲ host.k3d.internal                                                              │
 │ ┌──────┼──────────────── k3d "frugalia" ─────────────────────────────────────────────┐ │
 │ │      │                                                                              │ │
 │ │  ns kagent                                                                          │ │
 │ │  ┌─────────┐  invoke  ┌────────────────────────────┐  MCP  ┌──────────────────────┐ │ │
 │ │  │CronJobs ├─────────►│ kagent controller + Agents ├──────►│ frugalia-mcp (9 tools)│ │ │
 │ │  └─────────┘          │  rightsizing  zombies  spot│       └──┬───────────────┬───┘ │ │
 │ │  ┌─────────────┐      │  binpacking   operator(✍️) │          │ read (all ns) │PromQL│ │
 │ │  │alert-webhook├─────►│  ModelConfigs: gemini/groq/│          │ patch (demo)  ▼      │ │
 │ │  └──────▲──────┘      │  ollama                    │          ▼        ┌──────────┐ │ │
 │ │         │             └─────┬───────────┬──────────┘    Kubernetes API │Prometheus│ │ │
 │ │         │                   │MCP        │MCP                           └────┬─────┘ │ │
 │ │         │             ┌─────▼────┐ ┌────▼─────┐                             │       │ │
 │ │         │             │opencost  │ │slack-mcp ├──► Slack (free workspace)   │       │ │
 │ │         │             │MCP :8081 │ └──────────┘                             │       │ │
 │ │         │             └──────────┘                                          │       │ │
 │ │  ns monitoring: AlertManager ◄── PrometheusRule frugalia-rules ◄────────────┘       │ │
 │ │  ns demo: checkout · report-worker · web-frontend(+PDB) · no-requests ·             │ │
 │ │           old-reports-data (PVC) · legacy-api (LB)                                  │ │
 │ │  nodes: server-0 │ agent-0, agent-1 = standard-pool │ agent-2 = spot-pool (tainted) │ │
 │ └─────────────────────────────────────────────────────────────────────────────────────┘ │
 └─────────────────────────────────────────────────────────────────────────────────────────┘
```

## Runtime flows

### 1. Nightly audit (CronJob)
1. At 21:00 IST the CronJob `frugalia-rightsizing-audit` creates a Job (Forbid concurrency).
2. The `kagent-cmd` container runs `kagent invoke --agent frugalia-rightsizing --task "..."`.
3. kagent sends the task + system prompt + tool list to the `gemini-free` model.
4. The model calls `analyze_rightsizing("demo", 7)` on frugalia-mcp.
5. frugalia-mcp reads deployments (Kubernetes API) and p95/p99/OOM/throttling (Prometheus),
   computes recommendations and savings in Python, returns ≤ 50 compact rows.
6. The model calls `estimate_cost_savings` for the total (no LLM arithmetic).
7. The model writes summary + table + skipped list and calls the Slack tool to post it.
8. The Job finishes; it is deleted after 24 h (`ttlSecondsAfterFinished`).

### 2. Alert-triggered run
1. Prometheus evaluates `NamespaceCPUOverProvisioned` (used/requested < 20% for 6 h).
2. The alert fires with label `frugalia_workflow=rightsizing`.
3. AlertManager routes it (matcher `frugalia_workflow=~".+"`) to `alert-webhook:8080/alerts`.
4. The webhook skips resolved/duplicate alerts (6 h fingerprint window), builds a short task
   (summary ≤ 200 chars, marked as data) and answers **202** immediately.
5. In the background it runs `kagent invoke` for `frugalia-rightsizing`, retrying on 429.
6. Steps 3-7 of the nightly flow follow; AlertManager repeats at most every 24 h.

### 3. Approved remediation
1. A human asks `frugalia-operator` (kagent UI) to rightsize `checkout/nginx` in `demo`.
2. The operator calls `analyze_rightsizing` to get the recommendation (150m / 256Mi).
3. It calls `apply_resource_patch(...)` **without** a token → protected-namespace check →
   large-change guard → Kubernetes **dry run** → returns before/after + an HMAC token bound to
   the exact change (expires in 1 h).
4. The operator shows the diff and asks for explicit approval.
5. Only after "yes" it calls again **with** the token → token verified → real strategic-merge
   patch (RBAC allows `patch` in `demo` only) → audit line written.
6. It returns `kubectl rollout status deploy/checkout -n demo` for the human to watch.

### 4. Interactive question
1. A human asks a reporter agent, e.g. "which nodes are underused?".
2. The agent calls `check_nodepool_types` and `check_node_utilization`.
3. It answers with a summary and table, labelling any money as an estimate. Nothing is posted
   or changed unless the agent's workflow says so.

## Safety model (defence in depth)

| Layer | Mechanism |
|---|---|
| Prompt | one workflow per agent; reporters read-only; operator needs explicit approval |
| Tool list | only `frugalia-operator` has `apply_resource_patch` |
| Tool code | protected namespaces; allow-listed PromQL; namespace regex; large-change guard |
| Two-phase write | server-side dry run first; HMAC token bound to the change digest; 1 h TTL |
| RBAC | read cluster-wide (no secrets); `patch` deployments in `demo` only; **no delete anywhere** |
| Audit | JSON line per applied change (token id only) |
| Agents (dev) | `.claude/settings.json` denies git commits, deletes, `.env` reads |
| Known gap | the model sees the token → real approval must come from outside the model (ADR-004) |
