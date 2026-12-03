# =====================================================================
# FILE:        src/frugalia/tools/check_node_utilization.py
# PURPOSE:     MCP tool for bin-packing: for each node, what fraction of its allocatable CPU
#              and memory is REQUESTED by pods. Nodes below a threshold are "underused" and
#              their pods could be consolidated onto fewer nodes.
# SRS:         FR-BP-1, FR-BP-3, NFR-TOK-1
# MILESTONE:   M5
# LEARN FIRST: allocatable vs capacity, why the scheduler uses requests (not usage),
#              cluster autoscaler scale-down (Study Guide ch. 2; Free Ed. ch. 4 "Bin-packing")
# DEPENDS ON:  prometheus_client.run_named (node_cpu_requested_ratio, node_mem_requested_ratio),
#              models.NodeUtilization
# USED BY:     agent frugalia-binpacking; CronJob node-utilization
# FUNCTIONS:
#   by_node(samples) -> dict[str, float]   {labels["node"]: value}, NaN dropped.
#   check_node_utilization(threshold=0.4) -> list[NodeUtilization]   [MCP tool, read-only]
#     HOW:   1 run both queries  2 join by node name  3 underused = cpu ratio < threshold
#            4 sort by cpu ratio ascending (most wasteful first)  5 cap max_rows.
#     EDGE:  node missing from the memory query -> mem ratio 0.0; threshold must be 0..1
#            (Field validation).
#     TEST:  test_node_utilization.py: 0.2 -> underused; 0.8 -> not underused.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/check_node_utilization.py
#   uv run pytest tests/unit/test_node_utilization.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: requested/allocatable ratio per node (bin-packing)."""
#
# import math
# from typing import Annotated
#
# from pydantic import Field
#
# from frugalia.config import get_settings
# from frugalia.core import prometheus_client
# from frugalia.core.models import NodeUtilization, Sample
# from frugalia.core.server import mcp
#
#
# def by_node(samples: list[Sample]) -> dict[str, float]:
#     """Map node name -> value, skipping NaN and unlabeled series."""
#     return {s.labels["node"]: s.value for s in samples
#             if "node" in s.labels and not math.isnan(s.value)}
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def check_node_utilization(threshold: Annotated[float, Field(ge=0, le=1)] = 0.4) -> list[NodeUtilization]:
#     """Show requested/allocatable CPU and memory ratios per node. READ-ONLY.
#
#     A node is `underused` when its CPU requested ratio is below `threshold` (default 0.4 =
#     40%). Rows are sorted with the emptiest nodes first (max 50). Ratios are 0..1.
#     Use with check_nodepool_types to suggest consolidation; never drains nodes.
#     """
#     cpu = by_node(prometheus_client.run_named("node_cpu_requested_ratio"))
#     mem = by_node(prometheus_client.run_named("node_mem_requested_ratio"))
#     rows = [
#         NodeUtilization(node=node, cpu_requested_ratio=round(ratio, 3),
#                         mem_requested_ratio=round(mem.get(node, 0.0), 3), underused=ratio < threshold)
#         for node, ratio in cpu.items()
#     ]
#     rows.sort(key=lambda r: r.cpu_requested_ratio)
#     return rows[: get_settings().max_rows]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Using CPU USAGE instead of REQUESTS: the scheduler (and autoscaler) only looks at requests.
# - Forgetting the server node in k3d (it runs system pods and is often "underused").
# - Recommending a drain: Frugalia only reports; kubectl drain is denied for agents.
# =====================================================================
