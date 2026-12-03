# =====================================================================
# FILE:        src/frugalia/tools/apply_resource_patch.py
# PURPOSE:     The ONLY tool that writes to the cluster. It changes one container's CPU/memory
#              requests (and memory limit) on one Deployment using a two-phase flow:
#              phase 1 (no token) = server-side dry run + an approval token bound to the exact
#              change; phase 2 (token) = verify the token, apply for real, write the audit log.
# SRS:         FR-RM-1, FR-RM-2, FR-RM-3, FR-RM-4, FR-RM-5, FR-RM-6, NFR-SEC-1, NFR-SEC-5
# MILESTONE:   M7
# LEARN FIRST: strategic merge patch, server-side dry run (dryRun=All), HMAC tokens,
#              human-in-the-loop design, defence in depth (Study Guide ch. 7 "Safe automation";
#              Free Ed. ch. 7 "Remediation"; docs/DECISIONS.md ADR-004)
# DEPENDS ON:  k8s_client.apps_api/parse_cpu/parse_mem, safety.* (all of it),
#              models.PatchResult/AuditEntry
# USED BY:     ONLY agent frugalia-operator (kubernetes/agents/frugalia-operator.yaml)
# FUNCTIONS:
#   build_patch(container, cpu, mem) -> dict
#     WHAT:  strategic merge patch: containers list entry matched by `name`; sets requests
#            cpu+memory and limits.memory = memory request (no CPU limit -> no throttling).
#     WHY:   strategic merge merges list items by name, so other containers are untouched.
#   current_resources(namespace, deployment, container) -> dict
#     WHAT:  {"requests": {...}, "limits": {...}} of the container today.
#     EDGE:  container not found -> ToolError listing the containers that exist.
#   check_quantities(cpu, mem) -> tuple[float, float]
#     WHAT:  parse the strings; invalid ("lots") -> ToolError instead of a stack trace.
#   apply_resource_patch(namespace, deployment, container, cpu_request, memory_request,
#                        approval_token=None) -> PatchResult   [MCP tool, destructive]
#     HOW:   1 ensure_not_protected  2 build_patch + change_digest  3 current_resources (before)
#            4 guard_large_change  5a no token: patch with dry_run="All" -> dry_run_ok + token
#            5b token: verify_token else ToolError -> real patch -> audit_log -> applied.
#     EDGE:  token for a different change/expired/garbage -> ToolError("run a new dry run");
#            API errors (403 from RBAC, 404 deployment) propagate as errors to the agent.
#     TEST:  test_apply_patch.py: dry run uses dry_run="All" and returns a token; real apply
#            only with a valid token; audit file written; protected namespace refused.
# WHY THE TOKEN IS BOUND TO THE EXACT CHANGE:
#   The digest covers namespace + deployment + the full patch. A token approved for
#   "checkout 150m/256Mi" cannot be replayed for "checkout 10m/64Mi" or for another deployment.
# WHY RBAC IS A SECOND BARRIER:
#   Even if this code had a bug, the ServiceAccount can only `patch` deployments in namespace
#   `demo` (kubernetes/rbac.yaml) and has no delete verb anywhere. Defence in depth.
# HONEST LIMITATION:
#   The LLM sees the token in the dry-run result, so a misbehaving model COULD send it back
#   without asking a human. The system prompt forbids it, but a prompt is not a security
#   boundary. Real approval must come from outside the model (kagent UI approval, a Slack
#   button, or a CLI) - see docs/DECISIONS.md ADR-004, to be decided at M7.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/apply_resource_patch.py
#   uv run pytest tests/unit/test_apply_patch.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: two-phase (dry run + approval token) patch of container requests."""
#
# import datetime as dt
#
# from fastmcp.exceptions import ToolError
#
# from frugalia.core import k8s_client
# from frugalia.core.models import AuditEntry, PatchResult
# from frugalia.core.safety import (
#     audit_log,
#     change_digest,
#     ensure_not_protected,
#     guard_large_change,
#     make_token,
#     verify_token,
# )
# from frugalia.core.server import mcp
#
#
# def build_patch(container: str, cpu: str, mem: str) -> dict:
#     """Strategic merge patch for one container's requests and memory limit."""
#     resources = {"requests": {"cpu": cpu, "memory": mem}, "limits": {"memory": mem}}
#     return {"spec": {"template": {"spec": {"containers": [{"name": container, "resources": resources}]}}}}
#
#
# def current_resources(namespace: str, deployment: str, container: str) -> dict:
#     """The container's current requests/limits as plain string dicts."""
#     dep = k8s_client.apps_api().read_namespaced_deployment(deployment, namespace)
#     names = []
#     for c in dep.spec.template.spec.containers:
#         names.append(c.name)
#         if c.name == container:
#             res = c.resources
#             return {"requests": dict((res.requests if res else None) or {}),
#                     "limits": dict((res.limits if res else None) or {})}
#     raise ToolError(f"container '{container}' not found in {deployment}; containers: {names}")
#
#
# def check_quantities(cpu: str, mem: str) -> tuple[float, float]:
#     """Parse the requested values, turning bad input into a clear ToolError."""
#     try:
#         return k8s_client.parse_cpu(cpu), k8s_client.parse_mem(mem)
#     except ValueError as exc:
#         raise ToolError(f"invalid quantity: {exc}. Use values like '150m' and '256Mi'.") from exc
#
#
# @mcp.tool(annotations={"destructiveHint": True, "readOnlyHint": False})
# def apply_resource_patch(
#     namespace: str,
#     deployment: str,
#     container: str,
#     cpu_request: str,
#     memory_request: str,
#     approval_token: str | None = None,
# ) -> PatchResult:
#     """Change one container's CPU/memory requests. WRITES TO THE CLUSTER - two phases.
#
#     Phase 1: call WITHOUT approval_token. Runs a server-side dry run and returns the
#     before/after diff and an approval_token. Show the diff to the human and ask for explicit
#     approval. Phase 2: only after the human approved THIS exact diff in this conversation,
#     call again with the same arguments plus approval_token. Tokens expire after 1 hour and are
#     only valid for the exact same change. Memory limit is set equal to the memory request.
#     """
#     ensure_not_protected(namespace)
#     patch = build_patch(container, cpu_request, memory_request)
#     digest = change_digest(namespace, deployment, patch)
#     before = current_resources(namespace, deployment, container)
#     after = {"requests": {"cpu": cpu_request, "memory": memory_request}, "limits": {"memory": memory_request}}
#     new_cpu, new_mem = check_quantities(cpu_request, memory_request)
#     guard_large_change(k8s_client.parse_cpu(before["requests"].get("cpu")),
#                        k8s_client.parse_mem(before["requests"].get("memory")), new_cpu, new_mem)
#     api = k8s_client.apps_api()
#     if approval_token is None:
#         # # dry_run="All": the API server runs admission, validation and defaulting but stores
#         # # nothing. It catches typos and quota/LimitRange violations before the human approves.
#         # # A dict body is sent as a strategic-merge-patch by the Python client.
#         api.patch_namespaced_deployment(deployment, namespace, patch, dry_run="All")
#         return PatchResult(status="dry_run_ok", before=before, after=after,
#                            approval_token=make_token(digest),
#                            next_step="Show this diff to the human and ask for explicit approval.")
#     if not verify_token(approval_token, digest):
#         raise ToolError("approval token is invalid, expired or for a different change; run a new dry run")
#     api.patch_namespaced_deployment(deployment, namespace, patch)
#     audit_log(AuditEntry(ts=dt.datetime.now(dt.timezone.utc).isoformat(), namespace=namespace,
#                          deployment=deployment, container=container, before=before, after=after,
#                          token_id=approval_token.split(".")[0]))
#     return PatchResult(status="applied", before=before, after=after, approval_token=None,
#                        next_step=f"kubectl rollout status deploy/{deployment} -n {namespace}")
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Applying first and "dry running" afterwards, or skipping the dry run when a token exists
#   from an older change: the digest check is what makes the token safe - never bypass it.
# - Using a JSON merge patch: it REPLACES the whole containers list (other containers vanish).
# - Setting a CPU limit equal to the request: causes throttling; Frugalia sets only a memory limit.
# - Giving this tool to reporter agents. Only frugalia-operator may list it.
# - Forgetting the audit entry, or writing the full token into it.
# =====================================================================
