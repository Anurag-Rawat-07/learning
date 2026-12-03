# =====================================================================
# FILE:        src/frugalia/tools/detect_zombie_resources.py
# PURPOSE:     MCP tool that finds resources costing money while doing nothing: PVCs no pod
#              mounts (incl. Pending ones), LoadBalancer Services without ready endpoints and
#              Released PersistentVolumes. It prices each item and returns advice. It NEVER
#              deletes anything - deleting data is a human decision.
# SRS:         FR-ZR-1, FR-ZR-2, FR-ZR-3, FR-ZR-4, FR-CE-2, NFR-TOK-1
# MILESTONE:   M5
# LEARN FIRST: PVC/PV lifecycle (Bound, Pending, Released), reclaimPolicy, Services and
#              EndpointSlices (Study Guide ch. 2; Free Ed. ch. 4 "Zombie resources")
# DEPENDS ON:  k8s_client.list_pvcs/list_services/list_pvs/mounted_pvcs/has_ready_endpoints/
#              age_days, pricing.pvc_monthly_cost/lb_monthly_cost, models.Zombie*
# USED BY:     agent frugalia-zombies; CronJob zombie-resources; webhook (alert UnusedPVCs)
# FUNCTIONS:
#   is_protected(ns) -> bool                      ns in settings.protected_namespaces.
#   find_unused_pvcs(namespace) -> list[ZombiePVC]
#     WHAT:  PVCs not in mounted_pvcs, older than 1 day, not annotated frugalia.io/ignore="true".
#     WHY:   age >= 1 day avoids flagging a PVC whose pod is still being created.
#     EDGE:  Pending PVCs are included (on clouds they may still have provisioned disks);
#            protected namespaces skipped.
#     TEST:  test_zombies.py: orphan 5Gi PVC found; mounted PVC not found; ignored PVC not found.
#   find_idle_loadbalancers(namespace) -> list[IdleLoadBalancer]
#     WHAT:  type=LoadBalancer services where has_ready_endpoints is False.
#     TEST:  test_zombies.py.
#   find_released_pvs(namespace) -> list[ReleasedPV]
#     WHAT:  PVs with status.phase == "Released" (claim deleted, disk kept by reclaimPolicy Retain).
#     EDGE:  with a namespace, only PVs whose claimRef pointed to that namespace.
#   detect_zombie_resources(namespace=None) -> ZombieReport   [MCP tool, read-only]
#     HOW:   1 ns given -> ensure_not_protected  2 the three finders (each capped at max_rows)
#            3 total = sum of monthly_usd  4 fixed advice text.
#     TEST:  test_zombies.py; test_tool_output_size.py.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/detect_zombie_resources.py
#   uv run pytest tests/unit/test_zombies.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: find unused PVCs, idle load balancers and released volumes."""
#
# from frugalia.config import get_settings
# from frugalia.core import k8s_client
# from frugalia.core.models import IdleLoadBalancer, ReleasedPV, ZombiePVC, ZombieReport
# from frugalia.core.pricing import lb_monthly_cost, pvc_monthly_cost
# from frugalia.core.safety import ensure_not_protected
# from frugalia.core.server import mcp
#
# IGNORE_ANNOTATION = "frugalia.io/ignore"
# ADVICE = "Verify with the owning team and snapshot data before deleting. Frugalia never deletes."
#
#
# def is_protected(ns: str) -> bool:
#     """True if the namespace is in the protected list."""
#     return ns in get_settings().protected_namespaces
#
#
# def find_unused_pvcs(namespace: str | None) -> list[ZombiePVC]:
#     """PVCs that no pod mounts, older than one day and not marked ignore."""
#     mounted = k8s_client.mounted_pvcs(namespace)
#     result: list[ZombiePVC] = []
#     for pvc in k8s_client.list_pvcs(namespace):
#         ns, name = pvc.metadata.namespace, pvc.metadata.name
#         annotations = pvc.metadata.annotations or {}
#         age = k8s_client.age_days(pvc.metadata.creation_timestamp)
#         if is_protected(ns) or (ns, name) in mounted or age < 1:
#             continue
#         if annotations.get(IGNORE_ANNOTATION) == "true":
#             continue
#         size = (pvc.spec.resources.requests or {}).get("storage", "0")
#         result.append(ZombiePVC(namespace=ns, name=name, phase=pvc.status.phase or "Unknown",
#                                 size=size, age_days=age, monthly_usd=pvc_monthly_cost(size)))
#     return result[: get_settings().max_rows]
#
#
# def find_idle_loadbalancers(namespace: str | None) -> list[IdleLoadBalancer]:
#     """LoadBalancer services with no ready endpoints."""
#     result: list[IdleLoadBalancer] = []
#     for svc in k8s_client.list_services(namespace):
#         ns, name = svc.metadata.namespace, svc.metadata.name
#         if svc.spec.type != "LoadBalancer" or is_protected(ns):
#             continue
#         if k8s_client.has_ready_endpoints(ns, name):
#             continue
#         result.append(IdleLoadBalancer(namespace=ns, name=name, selector=svc.spec.selector or {},
#                                        monthly_usd=lb_monthly_cost()))
#     return result[: get_settings().max_rows]
#
#
# def find_released_pvs(namespace: str | None) -> list[ReleasedPV]:
#     """PersistentVolumes in phase Released (their claim is gone, the disk is not)."""
#     result: list[ReleasedPV] = []
#     for pv in k8s_client.list_pvs():
#         if pv.status.phase != "Released":
#             continue
#         claim_ns = pv.spec.claim_ref.namespace if pv.spec.claim_ref else None
#         if namespace is not None and claim_ns != namespace:
#             continue
#         size = (pv.spec.capacity or {}).get("storage", "0")
#         result.append(ReleasedPV(name=pv.metadata.name, size=size, monthly_usd=pvc_monthly_cost(size)))
#     return result[: get_settings().max_rows]
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def detect_zombie_resources(namespace: str | None = None) -> ZombieReport:
#     """Find resources that cost money but are unused. READ-ONLY - never deletes anything.
#
#     Returns unused PVCs (not mounted by any pod, older than 1 day), LoadBalancer services
#     with no ready endpoints, and Released PersistentVolumes, each with an estimated monthly
#     cost in USD (max 50 per list), plus the total. Omit namespace to scan all non-protected
#     namespaces. Always repeat the advice to the human: verify and snapshot before deleting.
#     """
#     if namespace is not None:
#         ensure_not_protected(namespace)
#     pvcs = find_unused_pvcs(namespace)
#     lbs = find_idle_loadbalancers(namespace)
#     pvs = find_released_pvs(namespace)
#     total = sum(i.monthly_usd for i in pvcs) + sum(i.monthly_usd for i in lbs) + sum(i.monthly_usd for i in pvs)
#     return ZombieReport(unused_pvcs=pvcs, idle_loadbalancers=lbs, released_pvs=pvs,
#                         total_monthly_usd=round(total, 2), advice=ADVICE)
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Only checking Running pods for mounts: a CrashLooping pod still uses its PVC.
# - Flagging a brand-new PVC before its pod starts (hence the 1-day age rule).
# - Using the legacy Endpoints API: EndpointSlices are the current source of truth.
# - Adding a "delete" option. Frugalia reports; humans delete (and RBAC forbids it anyway).
# =====================================================================
