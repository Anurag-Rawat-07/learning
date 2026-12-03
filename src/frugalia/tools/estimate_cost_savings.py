# =====================================================================
# FILE:        src/frugalia/tools/estimate_cost_savings.py
# PURPOSE:     MCP tool that adds up savings the agent collected from other tools, by category
#              (rightsizing, spot, zombie). It exists so the LLM never does arithmetic itself:
#              the final total in every report comes from deterministic code.
# SRS:         FR-CE-3, FR-CE-4, NFR-ACC-1
# MILESTONE:   M5
# LEARN FIRST: why LLMs are unreliable at arithmetic; "estimate" labelling in FinOps
#              (Free Ed. ch. 4 "Savings")
# DEPENDS ON:  models.SavingsItem, models.SavingsSummary
# USED BY:     reporter agents, at the end of each workflow
# FUNCTIONS:
#   estimate_cost_savings(items: list[SavingsItem]) -> SavingsSummary   [MCP tool, read-only]
#     WHAT:  {category: rounded sum}, total, label "potential monthly savings (estimate)".
#     HOW:   1 loop items, add monthly_usd to its category  2 round each and the total.
#     EDGE:  empty list -> by_category {}, total 0.0; negative values are accepted as given
#            (the agent copied them from a tool) but cannot come from our tools.
#     TEST:  test_cost_savings.py: two rightsizing + one zombie item sum correctly; empty list -> 0.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/estimate_cost_savings.py
#   uv run pytest tests/unit/test_cost_savings.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """MCP tool: sum savings by category so the LLM never does arithmetic."""
#
# from frugalia.core.models import SavingsItem, SavingsSummary
# from frugalia.core.server import mcp
#
#
# @mcp.tool(annotations={"readOnlyHint": True})
# def estimate_cost_savings(items: list[SavingsItem]) -> SavingsSummary:
#     """Add up monthly savings by category. READ-ONLY, pure calculation.
#
#     Pass one item per finding, copied from other Frugalia tools:
#     {category: rightsizing|spot|zombie, name, monthly_usd}. Returns the total per category and
#     overall, labelled as an ESTIMATE. Always use this tool for totals instead of adding numbers
#     yourself.
#     """
#     totals: dict[str, float] = {}
#     for item in items:
#         totals[item.category] = totals.get(item.category, 0.0) + item.monthly_usd
#     by_category = {category: round(value, 2) for category, value in totals.items()}
#     return SavingsSummary(by_category=by_category, total_monthly_usd=round(sum(totals.values()), 2))
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Summing the rounded category totals (rounding errors add up); sum the raw values.
# - Letting the agent present its own mental math instead of this tool's total (system prompt!).
# - Dropping the "estimate" label when posting to Slack.
# =====================================================================
