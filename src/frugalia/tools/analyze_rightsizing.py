# =====================================================================
# FILE:        src/frugalia/tools/analyze_rightsizing.py
# PURPOSE:     The main FinOps tool. For every container of every Deployment in a namespace it
#              compares the CPU/memory REQUEST with observed p95 CPU / p99 memory, recommends a
#              new request with headroom, prices the difference and returns a sorted table.
#              Unsafe cases (too young, no data, OOMKilled, throttled) are skipped with a reason.
# SRS:         FR-RS-1, FR-RS-2, FR-RS-3, FR-RS-4, FR-RS-5, FR-RS-6, FR-CE-1, NFR-TOK-1, NFR-ACC-1
# MILESTONE:   M5
# LEARN FIRST: requests vs limits, percentiles (why p95 for CPU and p99 for memory), headroom,
#              OOMKill and CFS throttling (Study Guide ch. 4-5; Free Ed. ch. 4 "Rightsizing")
# DEPENDS ON:  k8s_client.deployment_requests / parse_* / fmt_*, prometheus_client.run_named,
#              pricing.monthly_cost, safety.ensure_not_protected, models.RightsizingRow/Report
# USED BY:     agents frugalia-rightsizing and frugalia-operator; CronJob rightsizing-audit;
#              webhook (alert NamespaceCPUOverProvisioned)
# FUNCTIONS:
#   collapse(samples, pod_to_dep) -> dict[(deployment, container), float]
#     WHAT:  Prometheus returns one value per POD; keep the MAX per (deployment, container).
#     WHY:   all replicas share one request, so size for the busiest replica.
#     EDGE:  pods not in any deployment (bare pods, Jobs) and NaN values are ignored.
#     TEST:  test_rightsizing.py (two checkout pods, max is used).
#   fetch_metrics(ns, days, pod_to_dep) -> dict[str, dict]
#     WHAT:  runs cpu_p95, mem_p99, oom_killed, throttling and collapses each.
#   recommend(p95, p99) -> tuple[float, float]
#     WHAT:  cpu = max(p95*cpu_headroom, min_cpu), mem = max(p99*mem_headroom, min_mem),
#            then rounded UP through fmt_*/parse_* so the number equals what we would apply.
#     TEST:  checkout p95 0.12 -> 0.144 -> 150m; p99 180Mi -> 234Mi -> 256Mi.
#   skip_reason(info, key, metrics) -> str | None
#     WHAT:  first matching reason: younger than min_age_days, no metrics, OOMKilled, throttled.
#     WHY:   shrinking an OOMKilled or throttled container makes things worse (FR-RS-4).
#     TEST:  test_rightsizing.py (OOMKilled skipped, young deployment skipped).
#   build_row(ns, dep_name, container, info, p95, p99) -> RightsizingRow
#     WHAT:  saving = monthly_cost(current) - monthly_cost(min(rec, current)) per resource.
#     WHY:   min(): if we recommend MORE than today, that part is not a saving (it is a risk
#            fix), so it counts as 0 and a note "consider increasing" is added instead.
#   analyze_rightsizing(namespace, lookback_days=7) -> RightsizingReport  [MCP tool, read-only]
#     HOW:   1 ensure_not_protected  2 deployment_requests + pod->deployment map
#            3 fetch_metrics  4 per container: skip_reason or build_row
#            5 keep rows with saving >= min_saving_usd OR with a note (so under-provisioned and
#              no-requests containers still surface)  6 sort desc, cap max_rows, total, return.
#     EDGE:  lookback_days outside 3..30 -> rejected by FastMCP before our code runs.
#     TEST:  test_rightsizing.py; test_tool_output_size.py.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/analyze_rightsizing.py
#   uv run pytest tests/unit/test_rightsizing.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: rightsizing recommendations for one namespace."""
#
# import math
# from typing import Annotated
#
# from pydantic import Field
#
# from frugalia.config import get_settings
# from frugalia.core import k8s_client, prometheus_client
# from frugalia.core.models import RightsizingReport, RightsizingRow, Sample
# from frugalia.core.pricing import monthly_cost
# from frugalia.core.safety import ensure_not_protected
# from frugalia.core.server import mcp
#
# Key = tuple[str, str]  # (deployment, container)
#
#
# def collapse(samples: list[Sample], pod_to_dep: dict[str, str]) -> dict[Key, float]:
#     """Max value per (deployment, container) across that deployment's pods."""
#     result: dict[Key, float] = {}
#     for sample in samples:
#         deployment = pod_to_dep.get(sample.labels.get("pod", ""))
#         container = sample.labels.get("container", "")
#         if deployment is None or not container or math.isnan(sample.value):
#             continue
#         key = (deployment, container)
#         result[key] = max(result.get(key, 0.0), sample.value)
#     return result
#
#
# def fetch_metrics(ns: str, days: int, pod_to_dep: dict[str, str]) -> dict[str, dict[Key, float]]:
#     """Run the four queries rightsizing needs and collapse them per container."""
#     run = prometheus_client.run_named  # module attribute -> monkeypatchable in tests
#     return {
#         "cpu": collapse(run("cpu_p95", ns, days), pod_to_dep),
#         "mem": collapse(run("mem_p99", ns, days), pod_to_dep),
#         "oom": collapse(run("oom_killed", ns, days), pod_to_dep),
#         "throttle": collapse(run("throttling", ns, days), pod_to_dep),
#     }
#
#
# def recommend(p95_cpu: float, p99_mem: float) -> tuple[float, float]:
#     """Recommended (cores, bytes) with headroom, floors and rounding up."""
#     s = get_settings()
#     cpu = max(p95_cpu * s.cpu_headroom, s.min_cpu_cores)
#     mem = max(p99_mem * s.mem_headroom, s.min_mem_bytes)
#     # # Round-trip through the string format so the number matches what would be applied
#     # # (0.144 -> "150m" -> 0.15).
#     return k8s_client.parse_cpu(k8s_client.fmt_cpu(cpu)), k8s_client.parse_mem(k8s_client.fmt_mem(mem))
#
#
# def skip_reason(info: dict, key: Key, metrics: dict[str, dict[Key, float]]) -> str | None:
#     """Why this container must not be rightsized, or None if it is safe."""
#     s = get_settings()
#     if info["age_days"] < s.min_age_days:
#         return f"deployment younger than {s.min_age_days} days (not enough history)"
#     if key not in metrics["cpu"] or key not in metrics["mem"]:
#         return "no usage metrics found"
#     if key in metrics["oom"]:
#         return "OOMKilled recently - never shrink memory; consider increasing"
#     if metrics["throttle"].get(key, 0.0) > s.throttle_limit:
#         return f"CPU throttled more than {s.throttle_limit:.0%} of periods"
#     return None
#
#
# def build_row(ns: str, dep_name: str, container: str, info: dict, p95: float, p99: float) -> RightsizingRow:
#     """One table row with the recommendation and its monthly saving."""
#     cpu_req, mem_req = info["containers"][container]
#     replicas = info["replicas"]
#     cpu_rec, mem_rec = recommend(p95, p99)
#     current = monthly_cost(cpu_req, mem_req, replicas)
#     after = monthly_cost(min(cpu_rec, cpu_req), min(mem_rec, mem_req), replicas)
#     notes = []
#     if cpu_req == 0 or mem_req == 0:
#         notes.append("no requests set - add requests so the scheduler and cost reports work")
#     elif cpu_rec > cpu_req or mem_rec > mem_req:
#         notes.append("recommendation is above the current request - consider increasing")
#     return RightsizingRow(
#         namespace=ns, workload=dep_name, container=container, replicas=replicas,
#         cpu_request=cpu_req, cpu_p95=round(p95, 4), cpu_recommended=cpu_rec,
#         mem_request=mem_req, mem_p99=round(p99), mem_recommended=mem_rec,
#         monthly_saving_usd=round(current - after, 2), notes=notes,
#     )
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def analyze_rightsizing(
#     namespace: str, lookback_days: Annotated[int, Field(ge=3, le=30)] = 7
# ) -> RightsizingReport:
#     """Recommend CPU/memory requests for every Deployment container in a namespace. READ-ONLY.
#
#     Uses p95 CPU and p99 memory over lookback_days (3-30) plus headroom. Returns at most 50
#     rows sorted by estimated monthly saving (USD), the total, and `skipped` containers with the
#     reason (too young, no data, OOMKilled, throttled). CPU values are cores, memory bytes.
#     All savings are ESTIMATES. This tool never changes the cluster.
#     """
#     settings = get_settings()
#     ensure_not_protected(namespace)
#     deployments = k8s_client.deployment_requests(namespace)
#     pod_to_dep = {pod: name for name, info in deployments.items() for pod in info["pods"]}
#     metrics = fetch_metrics(namespace, lookback_days, pod_to_dep)
#     rows: list[RightsizingRow] = []
#     skipped: dict[str, str] = {}
#     for dep_name, info in deployments.items():
#         for container in info["containers"]:
#             key = (dep_name, container)
#             reason = skip_reason(info, key, metrics)
#             if reason:
#                 skipped[f"{dep_name}/{container}"] = reason
#                 continue
#             row = build_row(namespace, dep_name, container, info, metrics["cpu"][key], metrics["mem"][key])
#             if row.monthly_saving_usd >= settings.min_saving_usd or row.notes:
#                 rows.append(row)
#     rows.sort(key=lambda r: r.monthly_saving_usd, reverse=True)
#     rows = rows[: settings.max_rows]
#     return RightsizingReport(
#         namespace=namespace, lookback_days=lookback_days, rows=rows,
#         total_monthly_saving_usd=round(sum(r.monthly_saving_usd for r in rows), 2),
#         skipped=dict(list(skipped.items())[: settings.max_rows]),
#     )
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Summing per-pod usage instead of taking the max: 3 replicas look 3x busier than they are.
# - Recommending from the AVERAGE: averages hide peaks; percentiles are the industry norm.
# - Counting an increase as a negative saving: totals then look smaller than the real waste.
# - Forgetting the OOMKilled check: shrinking memory on a container that already OOMs.
# - Rows for containers without requests silently dropped (saving 0) - keep them via the note.
# =====================================================================
