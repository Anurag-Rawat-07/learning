# SRS Summary and Traceability

> **Note:** `docs/reference/Frugalia_Free_Edition_SRS.pdf` was not present when this scaffold
> was generated, so the IDs below were reconstructed from the scaffold specification. When you
> add the PDF, compare the IDs and wording, and fix this table (and the `SRS:` lines in file
> headers) where they differ. Where the two disagree, the scaffold prompt was followed.

Priority: **M** = must, **S** = should, **C** = could.

## Functional requirements

| ID | Requirement (one line) | Prio | Implemented in |
|---|---|---|---|
| FR-LAB-1 | Free local lab: k3d 1 server + 3 agents, agent-2 a labelled/tainted spot pool | M | infra/k3d-cluster.sh, scripts/lab-up.sh, kubernetes/namespaces.yaml |
| FR-LAB-2 | Demo namespace with deliberately wasteful workloads | M | kubernetes/demo-workloads/*.yaml |
| FR-DATA-1 | Read Kubernetes objects (pods, deployments, PVCs, services, nodes, PDBs, EndpointSlices) | M | core/k8s_client.py, tools/get_kubernetes_resources.py |
| FR-DATA-2 | Query Prometheus through named, allow-listed PromQL templates | M | config/queries.yaml, core/prometheus_client.py, tools/get_prometheus_metrics.py |
| FR-DATA-3 | All thresholds/URLs/paths configurable (no hard-coding) | M | config.py, config/*.yaml |
| FR-DATA-4 | Optional cross-check against OpenCost allocation | C | core/opencost_client.py, opencost-mcp, infra/helm-values/opencost.yaml |
| FR-MCP-1 | Serve tools over MCP Streamable HTTP on :8000/mcp | M | core/server.py, main.py, Dockerfile, kubernetes/frugalia-mcp.yaml |
| FR-MCP-2 | Exactly nine tools registered | M | tools/__init__.py, tools/*.py |
| FR-MCP-3 | Typed, schema-described tool results | M | core/models.py |
| FR-RS-1 | Rightsizing from p95 CPU / p99 memory over a 3-30 day lookback | M | tools/analyze_rightsizing.py, config/queries.yaml |
| FR-RS-2 | Headroom (1.2 / 1.3), floors (50m / 64Mi), round up (10m / 64Mi) | M | analyze_rightsizing.recommend, k8s_client.fmt_* |
| FR-RS-3 | Skip OOMKilled and throttled (> 10%) containers | M | analyze_rightsizing.skip_reason |
| FR-RS-4 | Skip deployments younger than min_age_days / without data | M | analyze_rightsizing.skip_reason |
| FR-RS-5 | Report savings sorted, capped, with total; drop < 1 USD | M | analyze_rightsizing.analyze_rightsizing |
| FR-RS-6 | Flag under-provisioned and no-request containers with notes | S | analyze_rightsizing.build_row |
| FR-ZR-1 | Detect PVCs not mounted by any pod (incl. Pending), > 24 h, not ignored | M | tools/detect_zombie_resources.py |
| FR-ZR-2 | Detect LoadBalancer services without ready endpoints | M | detect_zombie_resources, k8s_client.has_ready_endpoints |
| FR-ZR-3 | Detect Released PersistentVolumes | S | detect_zombie_resources.find_released_pvs |
| FR-ZR-4 | Never delete; always advise verify + snapshot | M | detect_zombie_resources.ADVICE, agents/frugalia-zombies.yaml |
| FR-SP-1 | Spot checks: stateless, ≥ 2 replicas, PDB, fast shutdown, not on spot | M | tools/identify_spot_candidates.py |
| FR-SP-2 | Report failed checks per deployment | M | identify_spot_candidates |
| FR-SP-3 | Estimate on-demand vs spot saving | M | identify_spot_candidates.spot_saving, pricing.monthly_cost |
| FR-SP-4 | Summarise node pools and spot pools | M | tools/check_nodepool_types.py |
| FR-BP-1 | Requested/allocatable CPU & memory per node | M | tools/check_node_utilization.py, queries.yaml |
| FR-BP-2 | Pool context for consolidation advice | S | check_nodepool_types, agents/frugalia-binpacking.yaml |
| FR-BP-3 | Mark nodes below a threshold as underused | M | check_node_utilization |
| FR-CE-1 | Monthly cost from requests with configurable unit prices | M | core/pricing.py, config/pricing.yaml |
| FR-CE-2 | Disk and load-balancer costs | M | pricing.pvc_monthly_cost, pricing.lb_monthly_cost |
| FR-CE-3 | Deterministic totals by category (no LLM arithmetic) | M | tools/estimate_cost_savings.py |
| FR-CE-4 | Label all savings as estimates | M | models.SavingsSummary.label, agent prompts |
| FR-RM-1 | Patch CPU/memory requests of one container (strategic merge) | M | tools/apply_resource_patch.py |
| FR-RM-2 | Server-side dry run before any change | M | apply_resource_patch (dry_run="All") |
| FR-RM-3 | Refuse protected namespaces | M | core/safety.ensure_not_protected |
| FR-RM-4 | Approval token bound to the exact change, with TTL | M | safety.change_digest/make_token/verify_token |
| FR-RM-5 | Audit log of every applied change | M | safety.audit_log, models.AuditEntry |
| FR-RM-6 | Refuse drastic cuts / values below floors | M | safety.guard_large_change |
| FR-AG-1 | One kagent Agent per workflow | M | kubernetes/agents/*.yaml |
| FR-AG-2 | Three free ModelConfigs (Gemini, Groq, Ollama) | M | kubernetes/model-configs.yaml, scripts/compare-models.sh |
| FR-AG-3 | Agents use frugalia-mcp, OpenCost MCP and Slack MCP tools | M | kubernetes/remote-mcp-servers.yaml, agents/*.yaml |
| FR-AG-4 | Reporter prompts: evidence only, estimates, summary + table + skipped, read-only | M | agents/frugalia-{rightsizing,zombies,spot,binpacking}.yaml |
| FR-AG-5 | Only frugalia-operator may write, after explicit approval | M | agents/frugalia-operator.yaml |
| FR-AUTO-1 | Nightly scheduled audits | M | kubernetes/cronjobs/*.yaml |
| FR-AUTO-2 | Staggered schedules, bounded retries and runtimes | M | cronjobs (Forbid, deadlines, backoffLimit 1) |
| FR-AUTO-3 | Alerts trigger the matching agent through a webhook | S | prometheus-alerts/*, webhook/* |
| FR-AUTO-4 | De-duplicate repeated alerts | S | webhook/agent_invoker.seen_recently, AlertManager repeat 24 h |
| FR-NOT-1 | Post reports to Slack | S | kubernetes/slack-mcp.yaml, agents |
| FR-NOT-2 | Restrict posting to the Frugalia channel | S | slack-mcp.yaml env |

## Non-functional requirements

| ID | Requirement (one line) | Prio | Implemented in |
|---|---|---|---|
| NFR-TOK-1 | Tool results ≤ ~1,000 tokens typical, max 50 rows | M | all tools (max_rows), models.py, test_tool_output_size.py |
| NFR-SEC-1 | Least-privilege RBAC; no delete verbs; patch only in demo | M | kubernetes/rbac.yaml, scripts/rbac-check.sh |
| NFR-SEC-2 | No secrets in code or git | M | .gitignore, secrets.example.yaml, .claude/settings.json, security.yaml |
| NFR-SEC-3 | Non-root, minimal containers | M | Dockerfiles, frugalia-mcp.yaml securityContext |
| NFR-SEC-4 | No free-form PromQL/injection from LLM input | M | prometheus_client.run_named (allow-list + regex) |
| NFR-SEC-5 | Constant-time token checks; human approval outside model (ADR-004) | M | safety.verify_token, docs/DECISIONS.md |
| NFR-FREE-1 | Runs entirely on free tools; no credit card | M | whole stack, README |
| NFR-FREE-2 | Respect free-tier LLM quotas (few runs/day, 429 backoff) | M | cronjobs, webhook dedupe/retries, evals opt-in |
| NFR-ACC-1 | Numbers computed deterministically and consistent with OpenCost | M | pricing.py, opencost.yaml, estimate_cost_savings |
| NFR-REL-1 | Retries on transient Prometheus errors | S | prometheus_client.query |
| NFR-REL-2 | Webhook responds fast; work in background | S | webhook/main.py |
| NFR-OBS-1 | Structured logs | S | log.py |
| NFR-MAINT-1 | Simple commands for every routine task | S | Makefile, scripts/, COMMANDS.md |
| NFR-MAINT-2 | Config-driven behaviour | M | config.py, config/*.yaml |
| NFR-TEST-1 | Unit tests without cluster/LLM, run in CI | M | tests/unit/, ci.yaml |
| NFR-TEST-2 | Tests use monkeypatch only | M | tests/conftest.py |
| NFR-TEST-3 | Integration tests against the lab (opt-in K3D=1) | S | tests/integration/ |
| NFR-TEST-4 | Agent behaviour evals (opt-in EVALS=1) | C | tests/evals/ |
