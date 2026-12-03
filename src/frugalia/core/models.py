# =====================================================================
# FILE:        src/frugalia/core/models.py
# PURPOSE:     Every data shape Frugalia passes around or returns from a tool, as pydantic
#              models. Tool return types are these models, so FastMCP publishes their JSON
#              schema to the LLM and the output is always small, typed and predictable.
# SRS:         FR-MCP-3, NFR-TOK-1, SRS section 7.1 (data model)
# MILESTONE:   M3
# LEARN FIRST: pydantic BaseModel, Field defaults, Literal types, model_dump_json
#              (Study Guide ch. 3 "Python for platform tools")
# DEPENDS ON:  pydantic
# USED BY:     core/prometheus_client.py (Sample), core/safety.py (AuditEntry), every tool,
#              tests (test_tool_output_size.py builds max-size instances)
# FUNCTIONS:
#   Sample(labels, value)                      one Prometheus result row.
#   RightsizingRow / RightsizingReport         output of analyze_rightsizing.
#   ZombiePVC / IdleLoadBalancer / ReleasedPV / ZombieReport   output of detect_zombie_resources.
#   SpotCandidate                              output row of identify_spot_candidates.
#   NodePoolSummary                            output row of check_nodepool_types.
#   NodeUtilization                            output row of check_node_utilization.
#   SavingsItem / SavingsSummary               input/output of estimate_cost_savings.
#   PatchResult                                output of apply_resource_patch.
#   AuditEntry                                 one line of the audit log.
#     WHAT:  plain data containers with type hints; no methods.
#     WHY:   validation for free, JSON schema for the LLM, and one place to see every shape.
#     HOW:   class X(BaseModel): field: type = default.
#     EDGE:  list/dict defaults are safe in pydantic (it copies them per instance), unlike
#            plain Python default arguments.
#     TEST:  test_tool_output_size.py (size budget); every tool test builds or reads them.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/models.py
#   uv run python -c "from frugalia.core.models import RightsizingRow; print(RightsizingRow.model_json_schema())"
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Pydantic models for every tool input/output (SRS section 7.1)."""
#
# from typing import Literal
#
# from pydantic import BaseModel
#
#
# class Sample(BaseModel):
#     """One Prometheus instant-vector result: label set + float value."""
#
#     labels: dict[str, str]
#     value: float
#
#
# # # ---------- rightsizing ----------
# # # Units: cpu_* in CORES (0.15 = 150m), mem_* in BYTES. Humans see strings only in
# # # apply_resource_patch; keeping numbers here makes the table easy to sort and sum.
# class RightsizingRow(BaseModel):
#     """One container's current request, observed usage and recommendation."""
#
#     namespace: str
#     workload: str
#     container: str
#     replicas: int
#     cpu_request: float
#     cpu_p95: float
#     cpu_recommended: float
#     mem_request: float
#     mem_p99: float
#     mem_recommended: float
#     monthly_saving_usd: float
#     notes: list[str] = []
#
#
# class RightsizingReport(BaseModel):
#     """Result of analyze_rightsizing for one namespace."""
#
#     namespace: str
#     lookback_days: int
#     rows: list[RightsizingRow]
#     total_monthly_saving_usd: float
#     # # "workload/container" -> reason it was skipped (OOMKilled, too young, no data, ...)
#     skipped: dict[str, str]
#
#
# # # ---------- zombies ----------
# class ZombiePVC(BaseModel):
#     """A PVC that no pod mounts (or that is stuck Pending)."""
#
#     namespace: str
#     name: str
#     phase: str
#     size: str
#     age_days: int
#     monthly_usd: float
#
#
# class IdleLoadBalancer(BaseModel):
#     """A Service of type LoadBalancer with no ready endpoints."""
#
#     namespace: str
#     name: str
#     selector: dict[str, str]
#     monthly_usd: float
#
#
# class ReleasedPV(BaseModel):
#     """A PersistentVolume whose claim was deleted but the disk still exists."""
#
#     name: str
#     size: str
#     monthly_usd: float
#
#
# class ZombieReport(BaseModel):
#     """Result of detect_zombie_resources."""
#
#     unused_pvcs: list[ZombiePVC]
#     idle_loadbalancers: list[IdleLoadBalancer]
#     released_pvs: list[ReleasedPV]
#     total_monthly_usd: float
#     advice: str
#
#
# # # ---------- spot ----------
# class SpotCandidate(BaseModel):
#     """Spot-readiness checks for one Deployment."""
#
#     deployment: str
#     checks: dict[str, bool]  # check name -> passed?
#     candidate: bool  # True only if every check passed
#     failed: list[str]  # names of failed checks (easy for the LLM to explain)
#     monthly_saving_usd: float
#
#
# class NodePoolSummary(BaseModel):
#     """Nodes grouped by node pool label."""
#
#     pool: str
#     spot: bool
#     nodes: int
#     node_names: list[str]
#
#
# # # ---------- bin-packing ----------
# class NodeUtilization(BaseModel):
#     """Requested/allocatable ratios for one node."""
#
#     node: str
#     cpu_requested_ratio: float
#     mem_requested_ratio: float
#     underused: bool
#
#
# # # ---------- savings ----------
# class SavingsItem(BaseModel):
#     """One saving the LLM passes into estimate_cost_savings."""
#
#     category: Literal["rightsizing", "spot", "zombie"]
#     name: str
#     monthly_usd: float
#
#
# class SavingsSummary(BaseModel):
#     """Totals per category. The label reminds every reader these are estimates."""
#
#     by_category: dict[str, float]
#     total_monthly_usd: float
#     label: str = "potential monthly savings (estimate)"
#
#
# # # ---------- remediation ----------
# class PatchResult(BaseModel):
#     """Result of apply_resource_patch (dry run or real apply)."""
#
#     status: Literal["dry_run_ok", "applied"]
#     before: dict
#     after: dict
#     approval_token: str | None
#     next_step: str
#
#
# class AuditEntry(BaseModel):
#     """One applied change, appended as a JSON line to the audit log."""
#
#     ts: str  # ISO-8601 UTC timestamp
#     namespace: str
#     deployment: str
#     container: str
#     before: dict
#     after: dict
#     token_id: str  # the token's issued-at part only - never the full token
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Adding big free-text fields (full YAML, events) to models: blows the token budget.
# - Mixing units (millicores in one field, cores in another). Cores and bytes everywhere.
# - Storing the full approval token in AuditEntry - store only token_id.
# - Renaming a field without updating agent system prompts that mention it.
# =====================================================================
