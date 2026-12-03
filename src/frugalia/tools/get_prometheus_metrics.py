# =====================================================================
# FILE:        src/frugalia/tools/get_prometheus_metrics.py
# PURPOSE:     MCP tool that runs ONE named query from config/queries.yaml and returns at most
#              50 rows of {labels, value}, highest values first. The LLM picks a query by name;
#              it can never send its own PromQL.
# SRS:         FR-DATA-2, FR-MCP-2, NFR-TOK-1, NFR-SEC-4
# MILESTONE:   M4
# LEARN FIRST: allow-listing instead of free-form input (Study Guide ch. 7 "Safe automation")
# DEPENDS ON:  frugalia.core.prometheus_client.run_named, frugalia.core.safety.ensure_not_protected,
#              frugalia.config.get_settings, frugalia.core.server.mcp
# USED BY:     interactive questions ("how efficient is namespace X?"), binpacking agent (optional)
# FUNCTIONS:
#   get_prometheus_metrics(query_name: str, namespace: str = "") -> list[dict]   [MCP tool, read-only]
#     WHAT:  run_named -> drop NaN -> sort by value desc -> first max_rows -> {labels, value}.
#     WHY:   generic but bounded access to metrics for questions the analysis tools do not cover.
#     HOW:   1. protected namespace -> ToolError  2. run_named (ValueError -> ToolError with the
#            list of known names, so the LLM can correct itself)  3. filter/sort/slice/round.
#     EDGE:  NaN values (0/0 divisions in PromQL) are dropped; empty result -> [].
#     TEST:  test_tool_output_size.py; integration test runs namespace_cpu_efficiency.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/get_prometheus_metrics.py
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: run one named PromQL query and return a small, sorted table."""
#
# import math
#
# from fastmcp.exceptions import ToolError
#
# from frugalia.config import get_settings
# from frugalia.core import prometheus_client
# from frugalia.core.safety import ensure_not_protected
# from frugalia.core.server import mcp
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def get_prometheus_metrics(query_name: str, namespace: str = "") -> list[dict]:
#     """Run a NAMED Prometheus query and return up to 50 rows {labels, value}. READ-ONLY.
#
#     query_name: one of cpu_p95, mem_p99, oom_killed, throttling, namespace_cpu_efficiency,
#     node_cpu_requested_ratio, node_mem_requested_ratio. Raw PromQL is not accepted.
#     namespace: required by the per-container queries; leave empty for cluster-wide ones.
#     Rows are sorted by value, highest first. CPU values are cores, memory values are bytes,
#     ratios are 0..1.
#     """
#     if namespace:
#         ensure_not_protected(namespace)
#     try:
#         samples = prometheus_client.run_named(query_name, namespace)
#     except ValueError as exc:
#         raise ToolError(str(exc)) from exc
#     samples = [s for s in samples if not math.isnan(s.value)]
#     samples.sort(key=lambda s: s.value, reverse=True)
#     return [{"labels": s.labels, "value": round(s.value, 4)}
#             for s in samples[: get_settings().max_rows]]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Adding a `promql: str` parameter "for flexibility": the LLM will write broken or huge queries.
# - Returning all series of a cluster-wide query (hundreds of rows) - always slice.
# - Letting ValueError escape: the LLM sees a generic error instead of the list of valid names.
# =====================================================================
