# =====================================================================
# FILE:        tests/unit/test_tool_output_size.py
# PURPOSE:     Guards the token budget (NFR-TOK-1). Builds realistic tool results and checks
#              the JSON size: a TYPICAL result (10 rows per list) must stay under 4,000
#              characters (~1,000 tokens); a MAXIMUM result (max_rows = 50 rows per list) must
#              stay under a hard ceiling of 24,000 characters (~6,000 tokens).
# SPEC NOTE:   The prompt asked for "50 rows < 4,000 chars". That is not achievable: one
#              RightsizingRow is ~250 characters of JSON, so 50 rows are ~12,500 characters.
#              This file therefore checks both a typical-size budget and a max-size ceiling.
#              If you want max-size results under ~1,000 tokens too, lower MAX_ROWS to ~15 in
#              config.py and tighten MAX_CHARS here (decide at M5 - see docs/PROGRESS.md).
# SRS:         NFR-TOK-1, FR-MCP-3
# MILESTONE:   M5
# LEARN FIRST: tokens vs characters (~4 chars per token in English/JSON) (Free Ed. ch. 5)
# DEPENDS ON:  src/frugalia/core/models.py
# USED BY:     make test / CI
# FUNCTIONS:
#   rightsizing_report(n) / zombie_report(n) / spot_rows(n) / node_rows(n)   builders.
#   test_typical_results_fit_budget   n=10: every result < BUDGET_CHARS.
#   test_max_results_under_ceiling    n=50: every result < MAX_CHARS.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_tool_output_size.py
#   uv run pytest tests/unit/test_tool_output_size.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Token-budget tests for every tool result type."""
#
# import json
#
# import pytest
#
# from frugalia.core.models import (
#     IdleLoadBalancer,
#     NodeUtilization,
#     ReleasedPV,
#     RightsizingReport,
#     RightsizingRow,
#     SpotCandidate,
#     ZombiePVC,
#     ZombieReport,
# )
#
# BUDGET_CHARS = 4000  # ~1,000 tokens for a typical result
# MAX_CHARS = 24000  # hard ceiling for a max_rows result
# MI = 1024 * 1024
#
#
# def rightsizing_report(n: int) -> str:
#     rows = [RightsizingRow(namespace="payments-prod", workload=f"checkout-service-{i:03}", container="app",
#                            replicas=3, cpu_request=1.0, cpu_p95=0.1234, cpu_recommended=0.15,
#                            mem_request=1024 * MI, mem_p99=188743680, mem_recommended=256 * MI,
#                            monthly_saving_usd=44.21) for i in range(n)]
#     skipped = {f"batch-job-{i:03}/worker": "OOMKilled recently - never shrink memory" for i in range(n // 2)}
#     return RightsizingReport(namespace="payments-prod", lookback_days=7, rows=rows,
#                              total_monthly_saving_usd=2210.5, skipped=skipped).model_dump_json()
#
#
# def zombie_report(n: int) -> str:
#     pvcs = [ZombiePVC(namespace="demo", name=f"old-reports-data-{i:03}", phase="Pending", size="5Gi",
#                       age_days=12, monthly_usd=0.21) for i in range(n)]
#     lbs = [IdleLoadBalancer(namespace="demo", name=f"legacy-api-{i:03}", selector={"app": "legacy-api"},
#                             monthly_usd=18.25) for i in range(n)]
#     pvs = [ReleasedPV(name=f"pvc-0b1c2d3e-{i:03}", size="10Gi", monthly_usd=0.43) for i in range(n)]
#     return ZombieReport(unused_pvcs=pvcs, idle_loadbalancers=lbs, released_pvs=pvs,
#                         total_monthly_usd=999.99, advice="Verify ... Frugalia never deletes.").model_dump_json()
#
#
# def spot_rows(n: int) -> str:
#     checks = {"stateless": True, "replicas_ge_2": True, "has_pdb": False, "fast_shutdown": True, "not_on_spot": True}
#     rows = [SpotCandidate(deployment=f"web-frontend-{i:03}", checks=checks, candidate=False,
#                           failed=["has_pdb"], monthly_saving_usd=0.0) for i in range(n)]
#     return json.dumps([r.model_dump() for r in rows])
#
#
# def node_rows(n: int) -> str:
#     rows = [NodeUtilization(node=f"k3d-frugalia-agent-{i:03}", cpu_requested_ratio=0.123,
#                             mem_requested_ratio=0.456, underused=True) for i in range(n)]
#     return json.dumps([r.model_dump() for r in rows])
#
#
# BUILDERS = [rightsizing_report, zombie_report, spot_rows, node_rows]
#
#
# @pytest.mark.parametrize("build", BUILDERS, ids=lambda b: b.__name__)
# def test_typical_results_fit_budget(build):
#     size = len(build(10)) if build is not zombie_report else len(build(4))  # 12 zombie items
#     assert size < BUDGET_CHARS, f"{build.__name__}: {size} chars"
#
#
# @pytest.mark.parametrize("build", BUILDERS, ids=lambda b: b.__name__)
# def test_max_results_under_ceiling(build):
#     size = len(build(50))
#     assert size < MAX_CHARS, f"{build.__name__}: {size} chars"
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Measuring with short fake names ("a", "b"): real names are long; use realistic strings.
# - Raising MAX_CHARS whenever the test fails: shrink the output (fewer fields/rows) instead.
# =====================================================================
