# Function Index

Every function, tool and class in implementation order. "Test" = the test file that covers it.

| # | File | Function / object | Purpose | SRS IDs | Test |
|---|---|---|---|---|---|
| 1 | `src/frugalia/config.py` | `Settings` | All tunables from env/.env with safe defaults | FR-DATA-3, NFR-MAINT-2 | test_config.py |
| 2 | `src/frugalia/config.py` | `Settings.split_commas` | Parse `"a,b,c"` for protected namespaces | NFR-MAINT-2 | test_config.py |
| 3 | `src/frugalia/config.py` | `get_settings()` | Cached single Settings instance | NFR-MAINT-2 | test_config.py |
| 4 | `src/frugalia/log.py` | `setup_logging(level)` | Configure root logger (JSON-like lines) | NFR-OBS-1 | - |
| 5 | `src/frugalia/log.py` | `get_logger(name)` | Named logger | NFR-OBS-1 | - |
| 6 | `src/frugalia/core/models.py` | `Sample` … `AuditEntry` (14 models) | Typed tool inputs/outputs | FR-MCP-3, NFR-TOK-1 | test_tool_output_size.py |
| 7 | `src/frugalia/core/k8s_client.py` | `parse_cpu(q)` | Quantity → cores | FR-DATA-1 | test_quantities.py |
| 8 | `src/frugalia/core/k8s_client.py` | `parse_mem(q)` | Quantity → bytes | FR-DATA-1 | test_quantities.py |
| 9 | `src/frugalia/core/k8s_client.py` | `fmt_cpu(cores)` | Cores → "150m", round up 10m | FR-RS-2 | test_quantities.py |
| 10 | `src/frugalia/core/k8s_client.py` | `fmt_mem(bytes)` | Bytes → "256Mi", round up 64Mi | FR-RS-2 | test_quantities.py |
| 11 | `src/frugalia/core/k8s_client.py` | `age_days(created)` | Days since creation | FR-RS-4, FR-ZR-1 | test_zombies.py |
| 12 | `src/frugalia/core/pricing.py` | `load_prices()` | Cached pricing.yaml | FR-CE-1 | test_pricing.py |
| 13 | `src/frugalia/core/pricing.py` | `monthly_cost(...)` | Requests → USD/month (on-demand or spot) | FR-CE-1, NFR-ACC-1 | test_pricing.py |
| 14 | `src/frugalia/core/pricing.py` | `pvc_monthly_cost(size)` | Disk size → USD/month | FR-CE-2 | test_pricing.py |
| 15 | `src/frugalia/core/pricing.py` | `lb_monthly_cost()` | Load balancer → USD/month | FR-CE-2 | test_pricing.py |
| 16 | `src/frugalia/core/safety.py` | `ensure_not_protected(ns)` | Refuse protected namespaces | FR-RM-3 | test_safety.py |
| 17 | `src/frugalia/core/safety.py` | `change_digest(...)` | SHA-256 fingerprint of one change | FR-RM-4 | test_safety.py |
| 18 | `src/frugalia/core/safety.py` | `sign(issued, digest)` | HMAC-SHA256 signature (32 hex) | FR-RM-4, NFR-SEC-5 | test_safety.py |
| 19 | `src/frugalia/core/safety.py` | `make_token(digest, issued)` | Approval token for one digest | FR-RM-4 | test_safety.py |
| 20 | `src/frugalia/core/safety.py` | `verify_token(token, digest)` | Validate format, TTL, signature | FR-RM-4, NFR-SEC-5 | test_safety.py |
| 21 | `src/frugalia/core/safety.py` | `guard_large_change(...)` | Refuse > 75% memory cuts / below floors | FR-RM-6 | test_safety.py |
| 22 | `src/frugalia/core/safety.py` | `audit_log(entry)` | Append JSON line | FR-RM-5 | test_apply_patch.py |
| 23 | `src/frugalia/core/k8s_client.py` | `load_kube()` | In-cluster or kubeconfig credentials | FR-DATA-1 | integration |
| 24 | `src/frugalia/core/k8s_client.py` | `core_api()` / `apps_api()` / `policy_api()` / `discovery_api()` | API client getters | FR-DATA-1 | test_apply_patch.py |
| 25 | `src/frugalia/core/k8s_client.py` | `list_deployments` / `list_pods` / `list_pvcs` / `list_services` / `list_pvs` / `list_nodes` / `list_pdbs` | `.items` wrappers (monkeypatchable) | FR-DATA-1 | test_zombies.py, test_spot_candidates.py |
| 26 | `src/frugalia/core/k8s_client.py` | `container_requests(containers)` | name → (cores, bytes) | FR-DATA-1 | test_spot_candidates.py |
| 27 | `src/frugalia/core/k8s_client.py` | `deployment_requests(ns)` | Replicas, age, pods, requests per deployment | FR-DATA-1, FR-RS-1 | test_rightsizing.py (faked), integration |
| 28 | `src/frugalia/core/k8s_client.py` | `mounted_pvcs(ns)` | PVCs referenced by pods | FR-ZR-1 | test_zombies.py |
| 29 | `src/frugalia/core/k8s_client.py` | `has_ready_endpoints(ns, svc)` | Any ready EndpointSlice endpoint | FR-ZR-2 | test_zombies.py |
| 30 | `src/frugalia/core/k8s_client.py` | `selector_matches(sel, labels)` | Label subset check | FR-SP-1 | test_spot_candidates.py |
| 31 | `src/frugalia/core/prometheus_client.py` | `load_queries()` | Cached queries.yaml | FR-DATA-2 | integration |
| 32 | `src/frugalia/core/prometheus_client.py` | `to_samples(result)` | API JSON → Samples | FR-DATA-2 | integration |
| 33 | `src/frugalia/core/prometheus_client.py` | `query(promql)` | Instant query with retries | FR-DATA-2, NFR-REL-1 | integration |
| 34 | `src/frugalia/core/prometheus_client.py` | `run_named(name, ns, days)` | Allow-listed, validated template query | FR-DATA-2, NFR-SEC-4 | test_rightsizing.py (faked) |
| 35 | `src/frugalia/core/opencost_client.py` | `allocation(window, aggregate)` | OpenCost cross-check | FR-DATA-4 | manual |
| 36 | `src/frugalia/core/server.py` | `mcp` | Shared FastMCP instance | FR-MCP-1 | manual |
| 37 | `src/frugalia/main.py` | `main()` | Register tools, serve HTTP :8000/mcp | FR-MCP-1, FR-MCP-2 | manual (`make run-local`) |
| 38 | `src/frugalia/tools/get_kubernetes_resources.py` | `get_kubernetes_resources` 🔧 | Compact object rows | FR-DATA-1, NFR-TOK-1 | test_tool_output_size.py, integration |
| 39 | `src/frugalia/tools/get_prometheus_metrics.py` | `get_prometheus_metrics` 🔧 | Named query, top 50 rows | FR-DATA-2, NFR-SEC-4 | integration |
| 40 | `src/frugalia/tools/check_nodepool_types.py` | `check_nodepool_types` 🔧 | Nodes per pool, spot flag | FR-SP-4, FR-BP-2 | test_spot_candidates.py |
| 41 | `src/frugalia/tools/analyze_rightsizing.py` | `collapse`, `fetch_metrics`, `recommend`, `skip_reason`, `build_row` | Rightsizing building blocks | FR-RS-1..6 | test_rightsizing.py |
| 42 | `src/frugalia/tools/analyze_rightsizing.py` | `analyze_rightsizing` 🔧 | Recommendations + savings per container | FR-RS-1..6, FR-CE-1 | test_rightsizing.py |
| 43 | `src/frugalia/tools/detect_zombie_resources.py` | `find_unused_pvcs`, `find_idle_loadbalancers`, `find_released_pvs` | Zombie finders | FR-ZR-1..3 | test_zombies.py |
| 44 | `src/frugalia/tools/detect_zombie_resources.py` | `detect_zombie_resources` 🔧 | Unused resources + costs + advice | FR-ZR-1..4 | test_zombies.py |
| 45 | `src/frugalia/tools/identify_spot_candidates.py` | `is_stateless`, `has_pdb`, `fast_shutdown`, `not_on_spot`, `run_checks`, `spot_saving` | Spot checks | FR-SP-1..3 | test_spot_candidates.py |
| 46 | `src/frugalia/tools/identify_spot_candidates.py` | `identify_spot_candidates` 🔧 | Spot readiness per deployment | FR-SP-1..3 | test_spot_candidates.py |
| 47 | `src/frugalia/tools/check_node_utilization.py` | `by_node`, `check_node_utilization` 🔧 | Requested/allocatable per node | FR-BP-1, FR-BP-3 | test_node_utilization.py |
| 48 | `src/frugalia/tools/estimate_cost_savings.py` | `estimate_cost_savings` 🔧 | Deterministic totals | FR-CE-3, FR-CE-4 | test_cost_savings.py |
| 49 | `src/frugalia/tools/apply_resource_patch.py` | `build_patch`, `current_resources`, `check_quantities` | Patch helpers | FR-RM-1, FR-RM-2 | test_apply_patch.py |
| 50 | `src/frugalia/tools/apply_resource_patch.py` | `apply_resource_patch` 🔧✍️ | Dry run + token, then apply + audit | FR-RM-1..6, NFR-SEC-5 | test_apply_patch.py |
| 51 | `webhook/models.py` | `Alert`, `AlertmanagerPayload` | AlertManager payload | FR-AUTO-3 | test_webhook.py |
| 52 | `webhook/agent_invoker.py` | `build_task(...)` | Workflow → (agent, task) | FR-AUTO-3 | test_webhook.py |
| 53 | `webhook/agent_invoker.py` | `seen_recently(fp, window_s)` | 6 h dedupe | FR-AUTO-4, NFR-FREE-2 | test_webhook.py |
| 54 | `webhook/agent_invoker.py` | `invoke_agent(agent, task)` | `kagent invoke` with 429 retries | FR-AUTO-3, NFR-REL-2 | manual (M8) |
| 55 | `webhook/main.py` | `receive_alerts` (POST /alerts) | Schedule agent runs, 202 | FR-AUTO-3 | test_webhook.py |
| 56 | `webhook/main.py` | `healthz` (GET /healthz) | Probe | NFR-REL-2 | test_webhook.py |
| 57 | `scripts/uncomment_reference.py` | `uncomment_line`, `uncomment_text`, `process_file`, `main` | Activate reference blocks (LIVE) | NFR-MAINT-1 | manual |
| 58 | `scripts/check_reference_blocks.py` | `is_checked`, `has_block`, `main` | Check every file has a block (LIVE) | NFR-MAINT-1 | manual |
| 59 | `tests/conftest.py` | `plain`, `fake_settings`, `make_*`, `fake_samples` | Test helpers | NFR-TEST-1 | - |
| 60 | `tests/evals/test_agent_evals.py` | `load_cases`, `run_agent`, `test_case` | LLM behaviour evals | NFR-TEST-4 | EVALS=1 |

🔧 = MCP tool (9 in total). ✍️ = the only tool that writes.
Shell functions (`require`, `guard_context`, `check`, `forward`, `use_model`, `ask`) are
documented in each script's header.
