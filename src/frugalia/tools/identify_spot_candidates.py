# =====================================================================
# FILE:        src/frugalia/tools/identify_spot_candidates.py
# PURPOSE:     MCP tool that checks each Deployment in a namespace against five spot-readiness
#              rules (stateless, >= 2 replicas, has a PDB, shuts down fast, not already on spot)
#              and estimates the monthly saving of moving it to the spot pool.
# SRS:         FR-SP-1, FR-SP-2, FR-SP-3, FR-CE-1, NFR-TOK-1
# MILESTONE:   M5
# LEARN FIRST: spot/preemptible nodes (30s notice on GKE), taints & tolerations, node
#              selectors, PodDisruptionBudgets, terminationGracePeriodSeconds
#              (Study Guide ch. 2; Free Ed. ch. 4 "Spot")
# DEPENDS ON:  k8s_client.list_deployments/list_pdbs/selector_matches/container_requests,
#              pricing.monthly_cost, safety.ensure_not_protected, models.SpotCandidate
# USED BY:     agent frugalia-spot; CronJob spot-migration
# FUNCTIONS:
#   is_stateless(pod_spec) -> bool          no PVC and no hostPath volumes.
#   has_pdb(dep, pdbs) -> bool              any PDB selector matches the pod template labels.
#   fast_shutdown(pod_spec) -> bool         grace period (default 30 if unset) <= 25 s, so the pod
#                                           can exit inside a ~30 s spot preemption notice.
#   not_on_spot(pod_spec) -> bool           no toleration with key cloud.google.com/gke-spot.
#   run_checks(dep, pdbs) -> dict[str, bool]   all five checks by name.
#   spot_saving(dep) -> float               monthly_cost(total requests, replicas)
#                                           - monthly_cost(..., spot=True).
#   identify_spot_candidates(namespace) -> list[SpotCandidate]   [MCP tool, read-only]
#     HOW:   1 ensure_not_protected  2 list deployments + PDBs  3 run_checks  4 candidate = all
#            passed; saving only for candidates (0.0 otherwise)  5 sort candidates first, then
#            by saving desc  6 cap max_rows.
#     EDGE:  terminationGracePeriodSeconds=0 is valid (instant) -> must not fall back to 30.
#     TEST:  test_spot_candidates.py: web-frontend is a candidate; a 1-replica deployment with a
#            PVC is not, with failed == ["stateless", "replicas_ge_2", ...].
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/identify_spot_candidates.py
#   uv run pytest tests/unit/test_spot_candidates.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: which Deployments could safely run on spot nodes?"""
#
# from frugalia.config import get_settings
# from frugalia.core import k8s_client
# from frugalia.core.models import SpotCandidate
# from frugalia.core.pricing import monthly_cost
# from frugalia.core.safety import ensure_not_protected
# from frugalia.core.server import mcp
#
# SPOT_KEY = "cloud.google.com/gke-spot"
# DEFAULT_GRACE_SECONDS = 30  # Kubernetes default when the field is not set
# MAX_GRACE_SECONDS = 25  # leave a few seconds of the ~30 s preemption notice
#
#
# def is_stateless(pod_spec) -> bool:
#     """True if the pod uses no PVC and no hostPath volume."""
#     for volume in pod_spec.volumes or []:
#         if volume.persistent_volume_claim or volume.host_path:
#             return False
#     return True
#
#
# def has_pdb(dep, pdbs: list) -> bool:
#     """True if any PodDisruptionBudget selects this deployment's pods."""
#     labels = dep.spec.template.metadata.labels or {}
#     for pdb in pdbs:
#         match_labels = pdb.spec.selector.match_labels if pdb.spec.selector else None
#         if k8s_client.selector_matches(match_labels, labels):
#             return True
#     return False
#
#
# def fast_shutdown(pod_spec) -> bool:
#     """True if the termination grace period fits inside a spot preemption notice."""
#     grace = pod_spec.termination_grace_period_seconds
#     if grace is None:  # NOT `grace or 30`: 0 is a valid, very fast value
#         grace = DEFAULT_GRACE_SECONDS
#     return grace <= MAX_GRACE_SECONDS
#
#
# def not_on_spot(pod_spec) -> bool:
#     """True if the pod does not already tolerate the spot taint."""
#     return all(t.key != SPOT_KEY for t in pod_spec.tolerations or [])
#
#
# def run_checks(dep, pdbs: list) -> dict[str, bool]:
#     """All five spot-readiness checks by name."""
#     pod_spec = dep.spec.template.spec
#     return {
#         "stateless": is_stateless(pod_spec),
#         "replicas_ge_2": (dep.spec.replicas or 0) >= 2,
#         "has_pdb": has_pdb(dep, pdbs),
#         "fast_shutdown": fast_shutdown(pod_spec),
#         "not_on_spot": not_on_spot(pod_spec),
#     }
#
#
# def spot_saving(dep) -> float:
#     """Monthly USD saved by running all replicas on spot prices."""
#     requests = k8s_client.container_requests(dep.spec.template.spec.containers).values()
#     cpu = sum(r[0] for r in requests)
#     mem = sum(r[1] for r in requests)
#     replicas = dep.spec.replicas or 0
#     return round(monthly_cost(cpu, mem, replicas) - monthly_cost(cpu, mem, replicas, spot=True), 2)
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def identify_spot_candidates(namespace: str) -> list[SpotCandidate]:
#     """Check which Deployments in a namespace could move to spot nodes. READ-ONLY.
#
#     Checks: stateless (no PVC/hostPath), replicas_ge_2, has_pdb, fast_shutdown (grace period
#     <= 25 s), not_on_spot. `candidate` is true only if all pass; `failed` lists the others.
#     monthly_saving_usd is an ESTIMATE (on-demand minus spot price) and 0 for non-candidates.
#     Returns at most 50 rows, candidates first. Never changes the cluster.
#     """
#     ensure_not_protected(namespace)
#     pdbs = k8s_client.list_pdbs(namespace)
#     result: list[SpotCandidate] = []
#     for dep in k8s_client.list_deployments(namespace):
#         checks = run_checks(dep, pdbs)
#         failed = [name for name, passed in checks.items() if not passed]
#         candidate = not failed
#         result.append(SpotCandidate(deployment=dep.metadata.name, checks=checks, candidate=candidate,
#                                     failed=failed, monthly_saving_usd=spot_saving(dep) if candidate else 0.0))
#     result.sort(key=lambda c: (c.candidate, c.monthly_saving_usd), reverse=True)
#     return result[: get_settings().max_rows]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - `grace or 30`: turns a valid 0 into 30 and wrongly fails fast_shutdown.
# - Forgetting replicas: one replica on spot = downtime on every preemption.
# - Calculating savings for non-candidates: totals then promise savings nobody can take.
# - Recommending spot for StatefulSets/databases: this tool only looks at Deployments on purpose.
# =====================================================================
