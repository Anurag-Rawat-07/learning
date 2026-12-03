# Roadmap - milestones M0 to M10

Each milestone: goal, files to activate, tasks, tests that must pass, SRS IDs covered.
Tick boxes as you go and log each session in `docs/PROGRESS.md`.

---

## M0 - Scaffold ✅
**Goal:** complete reference scaffold; nothing runs except `uv sync`.
- [x] Folder structure, headers, reference blocks, footers
- [x] Live helpers: `scripts/uncomment_reference.py`, `scripts/check_reference_blocks.py`
- [x] Guides: START_HERE, CLAUDE, IMPLEMENTATION_GUIDE, FUNCTION_INDEX, SRS_SUMMARY, COMMANDS
**Tests:** `uv sync`; `uv run python -c "import frugalia, webhook"`; `check_reference_blocks.py` → 0 missing.
**SRS:** -

## M1 - k3d lab + Prometheus + demo workloads
**Goal:** a running lab that starts collecting the metrics Frugalia needs (start early: rightsizing needs ≥ 3 days of history).
**Activate:** `infra/k3d-cluster.sh`, `infra/helm-values/kube-prometheus-stack.yaml`, `kubernetes/namespaces.yaml`, `kubernetes/demo-workloads/*.yaml`, `scripts/lab-up.sh`, `scripts/lab-down.sh`, `scripts/port-forward.sh`, `Makefile` (optional).
- [ ] Install Docker, k3d, kubectl, helm (COMMANDS.md §0)
- [ ] Create the cluster; verify node labels and the spot taint
- [ ] Install kube-prometheus-stack; all targets UP
- [ ] Apply demo workloads; checkout/report-worker/web-frontend Running, PVC Pending
- [ ] Port-forward Prometheus; run each query from `config/queries.yaml` by hand
- [ ] Write 3 self-check answers for Study Module 1-2 in LEARNING_NOTES.md
**Tests:** `kubectl get nodes` (4 Ready); Prometheus returns `container_cpu_usage_seconds_total{namespace="demo"}`.
**SRS:** FR-LAB-1, FR-LAB-2, FR-DATA-2 (manual)

## M2 - OpenCost + pricing.yaml
**Goal:** independent cost data with the same unit prices Frugalia uses.
**Activate:** `infra/helm-values/opencost.yaml`, `config/pricing.yaml`, `config/queries.yaml`, `src/frugalia/core/opencost_client.py` (optional).
- [ ] `helm show values opencost/opencost` - verify keys
- [ ] Install OpenCost; UI shows non-zero costs for `demo`
- [ ] Activate pricing.yaml; numbers equal OpenCost custom pricing
- [ ] Compute the checkout cost by hand (pricing.py worked example) and compare with OpenCost
- [ ] Try the OpenCost MCP port (8081) with an MCP client
**Tests:** `curl localhost:9003/allocation/compute?window=1d&aggregate=namespace` returns data.
**SRS:** FR-DATA-4, FR-CE-1, NFR-ACC-1

## M3 - config, models, quantities, pricing, safety (pure Python)
**Goal:** the deterministic core, fully unit tested, no cluster needed.
**Activate:** `src/frugalia/config.py`, `log.py`, `core/models.py`, `core/k8s_client.py` (quantity functions first), `core/pricing.py`, `core/safety.py`, `tests/conftest.py`, `tests/unit/test_config.py`, `test_quantities.py`, `test_pricing.py`, `test_safety.py`.
- [ ] Settings + test_config
- [ ] Logging helpers
- [ ] All pydantic models
- [ ] parse/fmt quantity functions + test_quantities
- [ ] pricing + test_pricing (52.34 / 11.02 / 0.21 / 18.25)
- [ ] safety + test_safety (tokens, protected ns, large cut)
- [ ] `uv run ruff check .` clean
**Tests:** `uv run pytest tests/unit/test_config.py tests/unit/test_quantities.py tests/unit/test_pricing.py tests/unit/test_safety.py -q`
**SRS:** FR-DATA-3, FR-CE-1, FR-CE-2, FR-RM-3, FR-RM-4, FR-RM-6, NFR-MAINT-2, NFR-SEC-5, NFR-TEST-1, NFR-TEST-2

## M4 - Prometheus client + read-only tools
**Goal:** a local MCP server with the first read-only tools, talking to the lab.
**Activate:** `core/k8s_client.py` (API helpers), `core/prometheus_client.py`, `core/server.py`, `main.py`, `tools/__init__.py` (incrementally), `tools/get_kubernetes_resources.py`, `tools/get_prometheus_metrics.py`, `tools/check_nodepool_types.py`.
- [ ] load_kube + list helpers; try them from a Python shell against the lab
- [ ] prometheus_client.query/run_named against the port-forward
- [ ] FastMCP server + main; `make run-local`
- [ ] 3 read-only tools; call them from MCP Inspector
- [ ] Check each tool result size by eye (≤ 50 rows, compact)
**Tests:** `test_spot_candidates.py::test_nodepool_summary`; manual MCP Inspector calls.
**SRS:** FR-DATA-1, FR-DATA-2, FR-MCP-1, FR-MCP-2, FR-SP-4, NFR-SEC-4, NFR-REL-1, NFR-TOK-1

## M5 - Analysis tools + savings
**Goal:** the FinOps brain: rightsizing, zombies, spot, bin-packing, totals.
**Activate:** `tools/analyze_rightsizing.py`, `detect_zombie_resources.py`, `identify_spot_candidates.py`, `check_node_utilization.py`, `estimate_cost_savings.py`, their unit tests, `test_tool_output_size.py`, `tests/integration/test_k3d_lab.py`.
- [ ] analyze_rightsizing + test (checkout 150m/256Mi, 44.21)
- [ ] detect_zombie_resources + test (18.89)
- [ ] identify_spot_candidates + test (web-frontend 9.77)
- [ ] check_node_utilization + test
- [ ] estimate_cost_savings + test
- [ ] Decide the output-size question (PROGRESS.md "Open decisions") and finish test_tool_output_size
- [ ] Integration tests green against the lab (≥ 3 days old)
**Tests:** `uv run pytest tests/unit -q`; `K3D=1 uv run pytest -m integration -q`
**SRS:** FR-RS-1..6, FR-ZR-1..4, FR-SP-1..3, FR-BP-1, FR-BP-3, FR-CE-2..4, NFR-TOK-1, NFR-TEST-3

## M6 - Deploy frugalia-mcp + RBAC
**Goal:** frugalia-mcp running in the cluster with least-privilege RBAC.
**Activate:** `Dockerfile`, `kubernetes/rbac.yaml`, `kubernetes/frugalia-mcp.yaml`, `scripts/rbac-check.sh`, Makefile build/import/deploy.
- [ ] Create `frugalia-secrets` (COMMANDS.md §7)
- [ ] `make build import`
- [ ] Apply RBAC; `make rbac-check` all PASS
- [ ] `make deploy`; pod Ready; tools listed via port-forward :8000
- [ ] Confirm the pod cannot read secrets (`kubectl auth can-i` in rbac-check)
**Tests:** `make rbac-check`; `kubectl -n kagent rollout status deploy/frugalia-mcp`.
**SRS:** FR-MCP-1, NFR-SEC-1, NFR-SEC-2, NFR-SEC-3

## M7 - kagent + 3 ModelConfigs + agents + apply_resource_patch + operator
**Goal:** agents that answer FinOps questions; one safe write path.
**Activate:** `kubernetes/model-configs.yaml`, `remote-mcp-servers.yaml`, `agents/*.yaml`, `tools/apply_resource_patch.py`, `tests/unit/test_apply_patch.py`, `tests/evals/*`, `scripts/compare-models.sh`.
- [ ] Install kagent (lab-up without SKIP_KAGENT); create model secrets
- [ ] ModelConfigs with currently free models; RemoteMCPServers discover tools
- [ ] Four reporter agents answer in the kagent UI
- [ ] apply_resource_patch + test_apply_patch
- [ ] Operator agent: dry run → diff → "yes" → applied → audit line
- [ ] **Decide ADR-004** (who approves) and record it in DECISIONS.md
- [ ] compare-models.sh once; fill MODEL_COMPARISON.md
- [ ] Run evals once (`EVALS=1`), record results
**Tests:** `uv run pytest tests/unit/test_apply_patch.py -q`; evals (manual, quota!).
**SRS:** FR-AG-1..5, FR-RM-1..6, FR-DATA-4, NFR-SEC-5, NFR-FREE-2, NFR-TEST-4

## M8 - CronJobs, alerts, webhook, Slack
**Goal:** nightly reports and alert-triggered runs in Slack, within free quotas.
**Activate:** `kagent-cmd/Dockerfile`, `kubernetes/cronjobs/*.yaml`, `kubernetes/prometheus-alerts/*.yaml`, `webhook/*`, `kubernetes/webhook/deployment.yaml`, `kubernetes/slack-mcp.yaml`, `tests/unit/test_webhook.py`.
- [ ] Slack app + free workspace; Slack MCP server posts a test message
- [ ] kagent-cmd image; one manual Job per CronJob
- [ ] Webhook + test_webhook; deploy; healthz OK
- [ ] Alert rules + AlertManager routing; test with a temporary `for: 5m`, then restore
- [ ] One full night of reports in Slack
**Tests:** `uv run pytest tests/unit/test_webhook.py -q`; manual jobs.
**SRS:** FR-AUTO-1..4, FR-NOT-1, FR-NOT-2, NFR-REL-2, NFR-FREE-2

## M9 - CI
**Goal:** every push is linted, type-checked, tested and scanned - for free.
**Activate:** `github-workflows-reference/*.yaml` → move to `.github/workflows/`.
- [ ] ci.yaml green (no secrets needed)
- [ ] manifests.yaml green (kubeconform)
- [ ] security.yaml green (Trivy; pinned action)
- [ ] release.yaml pushes images on a test tag
- [ ] `uv run mypy src webhook` clean
**Tests:** all workflows green on a pull request.
**SRS:** NFR-TEST-1, NFR-MAINT-1, NFR-SEC-2, NFR-SEC-3

## M10 - Polish
**Goal:** a project you can show.
- [ ] README: real results (savings table, Slack screenshot), architecture image
- [ ] Short demo video (lab → report → approved patch)
- [ ] `/free-tier-check` clean; RUNBOOK updated with problems you met
- [ ] LEARNING_NOTES complete for modules 1-8
- [ ] Add a LICENSE
**Tests:** everything above still green.
**SRS:** all (final review against SRS_SUMMARY.md)
