# =====================================================================
# FILE:        tests/unit/test_cost_savings.py
# PURPOSE:     Tests estimate_cost_savings: sums per category and in total, rounds to cents,
#              keeps the "estimate" label; an empty list gives zero.
# SRS:         FR-CE-3, FR-CE-4
# MILESTONE:   M5
# LEARN FIRST: see test_pricing.py
# DEPENDS ON:  src/frugalia/tools/estimate_cost_savings.py, models.SavingsItem
# USED BY:     make test / CI
# FUNCTIONS:
#   test_sums_by_category    44.21 + 9.77 rightsizing, 0.21 zombie -> 53.98 / 0.21 / 54.19.
#   test_empty               [] -> {} and 0.0.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_cost_savings.py
#   uv run pytest tests/unit/test_cost_savings.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the estimate_cost_savings tool."""
#
# from frugalia.core.models import SavingsItem
# from frugalia.tools.estimate_cost_savings import estimate_cost_savings
# from tests.conftest import plain
#
#
# def test_sums_by_category():
#     items = [
#         SavingsItem(category="rightsizing", name="checkout/nginx", monthly_usd=44.21),
#         SavingsItem(category="rightsizing", name="report-worker/worker", monthly_usd=9.77),
#         SavingsItem(category="zombie", name="old-reports-data", monthly_usd=0.21),
#     ]
#     summary = plain(estimate_cost_savings)(items)
#     assert summary.by_category == {"rightsizing": 53.98, "zombie": 0.21}
#     assert summary.total_monthly_usd == 54.19
#     assert "estimate" in summary.label
#
#
# def test_empty():
#     summary = plain(estimate_cost_savings)([])
#     assert summary.by_category == {}
#     assert summary.total_monthly_usd == 0.0
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Passing dicts instead of SavingsItem when calling the plain function (FastMCP converts
#   JSON for real calls; direct Python calls need the model objects).
# =====================================================================
