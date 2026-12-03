# =====================================================================
# FILE:        src/frugalia/tools/get_kubernetes_resources.py
# PURPOSE:     MCP tool that lists pods, deployments, PVCs, services or nodes as COMPACT rows
#              (name, namespace, status, key requests, age). It never returns full Kubernetes
#              objects, which would cost thousands of tokens each.
# SRS:         FR-DATA-1, FR-MCP-2, NFR-TOK-1
# MILESTONE:   M4
# LEARN FIRST: Kubernetes object fields (metadata/spec/status), Literal types in tool schemas
#              (Study Guide ch. 2 "Kubernetes objects"; ch. 6 "MCP")
# DEPENDS ON:  frugalia.core.server.mcp, frugalia.core.k8s_client (list_* helpers, fmt_*,
#              container_requests, age_days), frugalia.config.get_settings
# USED BY:     all reporter agents (optional context), interactive questions
# FUNCTIONS:
#   pod_row(p) / deployment_row(d) / pvc_row(p) / service_row(s) / node_row(n) -> dict
#     WHAT:  pick 4-7 small fields from an object.   WHY: one tiny function per kind is easier
#            to read than one big if/else.   EDGE: missing status/spec fields -> "" or "Unknown".
#   fetch(kind, namespace) -> list
#     WHAT:  calls the right k8s_client list function.   EDGE: nodes ignore namespace.
#   get_kubernetes_resources(kind, namespace=None, limit=50) -> list[dict]   [MCP tool, read-only]
#     WHAT:  compact rows for one kind, at most min(limit, max_rows).
#     HOW:   1. clamp limit to 1..max_rows  2. fetch  3. map with the row function  4. slice.
#     EDGE:  unknown kind is impossible (Literal -> FastMCP validates); empty cluster -> [].
#     TEST:  test_tool_output_size.py (50 rows stay small); integration test lists demo pods.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/get_kubernetes_resources.py
#   add its import in tools/__init__.py; make run-local; call it from an MCP client.
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: compact listing of common Kubernetes objects."""
#
# from typing import Literal
#
# from frugalia.config import get_settings
# from frugalia.core import k8s_client
# from frugalia.core.server import mcp
#
# # # NOTE: we import the MODULE k8s_client (not its functions) and call k8s_client.list_pods(...).
# # # That way a test's monkeypatch.setattr(k8s_client, "list_pods", fake) is seen here too.
#
# Kind = Literal["pods", "deployments", "pvcs", "services", "nodes"]
#
#
# def total_requests(containers: list) -> tuple[str, str]:
#     """Sum container requests and format them ('300m', '512Mi'); zero -> ''."""
#     values = k8s_client.container_requests(containers).values()
#     cpu = sum(v[0] for v in values)
#     mem = sum(v[1] for v in values)
#     return (k8s_client.fmt_cpu(cpu) if cpu else "", k8s_client.fmt_mem(mem) if mem else "")
#
#
# def pod_row(p) -> dict:
#     """Compact pod row."""
#     cpu, mem = total_requests(p.spec.containers)
#     return {"name": p.metadata.name, "namespace": p.metadata.namespace,
#             "status": p.status.phase or "Unknown", "node": p.spec.node_name or "",
#             "cpu_request": cpu, "mem_request": mem,
#             "age_days": k8s_client.age_days(p.metadata.creation_timestamp)}
#
#
# def deployment_row(d) -> dict:
#     """Compact deployment row (requests are per pod)."""
#     cpu, mem = total_requests(d.spec.template.spec.containers)
#     ready = d.status.ready_replicas or 0
#     return {"name": d.metadata.name, "namespace": d.metadata.namespace,
#             "status": f"{ready}/{d.spec.replicas} ready", "cpu_request": cpu, "mem_request": mem,
#             "age_days": k8s_client.age_days(d.metadata.creation_timestamp)}
#
#
# def pvc_row(p) -> dict:
#     """Compact PVC row."""
#     size = (p.spec.resources.requests or {}).get("storage", "")
#     return {"name": p.metadata.name, "namespace": p.metadata.namespace,
#             "status": p.status.phase or "Unknown", "size": size,
#             "age_days": k8s_client.age_days(p.metadata.creation_timestamp)}
#
#
# def service_row(s) -> dict:
#     """Compact service row."""
#     return {"name": s.metadata.name, "namespace": s.metadata.namespace,
#             "status": s.spec.type, "selector": s.spec.selector or {},
#             "age_days": k8s_client.age_days(s.metadata.creation_timestamp)}
#
#
# def node_row(n) -> dict:
#     """Compact node row with pool label and allocatable capacity."""
#     labels = n.metadata.labels or {}
#     ready = [c.status for c in n.status.conditions or [] if c.type == "Ready"]
#     return {"name": n.metadata.name, "status": "Ready" if ready == ["True"] else "NotReady",
#             "pool": labels.get("cloud.google.com/gke-nodepool", "default"),
#             "cpu_allocatable": n.status.allocatable.get("cpu", ""),
#             "mem_allocatable": n.status.allocatable.get("memory", ""),
#             "age_days": k8s_client.age_days(n.metadata.creation_timestamp)}
#
#
# def fetch(kind: str, namespace: str | None) -> list:
#     """Call the k8s_client list function for this kind."""
#     if kind == "pods":
#         return k8s_client.list_pods(namespace)
#     if kind == "deployments":
#         if namespace is None:
#             return k8s_client.apps_api().list_deployment_for_all_namespaces().items
#         return k8s_client.list_deployments(namespace)
#     if kind == "pvcs":
#         return k8s_client.list_pvcs(namespace)
#     if kind == "services":
#         return k8s_client.list_services(namespace)
#     return k8s_client.list_nodes()
#
#
# ROW_FUNCTIONS = {"pods": pod_row, "deployments": deployment_row, "pvcs": pvc_row,
#                  "services": service_row, "nodes": node_row}
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def get_kubernetes_resources(kind: Kind, namespace: str | None = None, limit: int = 50) -> list[dict]:
#     """List Kubernetes objects of one kind as compact rows. READ-ONLY.
#
#     kind: one of pods, deployments, pvcs, services, nodes.
#     namespace: limit to one namespace (ignored for nodes); omit for all namespaces.
#     Returns at most 50 rows with name, namespace, status, key requests and age_days.
#     Never returns full objects. Use the analysis tools for cost questions.
#     """
#     limit = max(1, min(limit, get_settings().max_rows))
#     items = fetch(kind, namespace)
#     return [ROW_FUNCTIONS[kind](item) for item in items[:limit]]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Returning obj.to_dict(): one pod is ~3-5k tokens; 50 pods would exhaust the free tier.
# - `from frugalia.core.k8s_client import list_pods`: monkeypatching the module then has no effect here.
# - Trusting `limit` from the LLM: always clamp to max_rows.
# - Assuming status fields exist on brand-new objects (phase can be None) - default them.
# =====================================================================
