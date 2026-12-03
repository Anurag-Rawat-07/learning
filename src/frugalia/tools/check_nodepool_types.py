# =====================================================================
# FILE:        src/frugalia/tools/check_nodepool_types.py
# PURPOSE:     MCP tool that groups the cluster's nodes by node pool and marks which pools are
#              spot. The spot and binpacking agents use it to say "you have a spot pool with
#              1 node" before recommending moves.
# SRS:         FR-SP-4, FR-BP-2, NFR-TOK-1
# MILESTONE:   M4
# LEARN FIRST: node labels, GKE node pool labels (cloud.google.com/gke-nodepool,
#              cloud.google.com/gke-spot); in k3d these are set by infra/k3d-cluster.sh
#              (Free Ed. ch. 2 "The k3d lab")
# DEPENDS ON:  k8s_client.list_nodes, models.NodePoolSummary
# USED BY:     agents frugalia-spot, frugalia-binpacking
# FUNCTIONS:
#   check_nodepool_types() -> list[NodePoolSummary]   [MCP tool, read-only]
#     WHAT:  one row per pool: name, spot flag, node count, node names.
#     HOW:   1 list nodes  2 pool = label gke-nodepool or "default"  3 spot if label
#            gke-spot == "true" on any node of the pool  4 sort by pool name.
#     EDGE:  nodes without labels -> pool "default", spot False (the k3d server node).
#     TEST:  test_spot_candidates.py has a small case for it (lab: default, standard-pool, spot-pool).
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/check_nodepool_types.py
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: summarise node pools and which of them are spot."""
#
# from frugalia.config import get_settings
# from frugalia.core import k8s_client
# from frugalia.core.models import NodePoolSummary
# from frugalia.core.server import mcp
#
# POOL_LABEL = "cloud.google.com/gke-nodepool"
# SPOT_LABEL = "cloud.google.com/gke-spot"
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def check_nodepool_types() -> list[NodePoolSummary]:
#     """Group cluster nodes by node pool and mark spot pools. READ-ONLY.
#
#     Returns one row per pool: pool name ('default' if unlabeled), spot (true/false),
#     node count and node names. Use it before recommending spot moves or consolidation.
#     """
#     pools: dict[str, NodePoolSummary] = {}
#     for node in k8s_client.list_nodes():
#         labels = node.metadata.labels or {}
#         name = labels.get(POOL_LABEL, "default")
#         summary = pools.setdefault(name, NodePoolSummary(pool=name, spot=False, nodes=0, node_names=[]))
#         summary.nodes += 1
#         summary.node_names.append(node.metadata.name)
#         if labels.get(SPOT_LABEL) == "true":
#             summary.spot = True
#     return sorted(pools.values(), key=lambda p: p.pool)[: get_settings().max_rows]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Checking the TAINT to detect spot: labels are the reliable signal; taints vary by setup.
# - Comparing the label to True (bool): label values are strings, use "true".
# - Listing every node's full object - only names and counts are needed.
# =====================================================================
