"""The nine MCP tools; importing this package registers them on frugalia.core.server.mcp."""

# =====================================================================
# FILE:        src/frugalia/tools/__init__.py
# PURPOSE:     Importing this package imports all nine tool modules, so each module's
#              @mcp.tool decorator runs and registers its function on the shared server.
#              The docstring above is LIVE; the imports below are the REFERENCE.
# SRS:         FR-MCP-2
# MILESTONE:   M4 (add each import as you activate that tool)
# LEARN FIRST: Python import side effects, package __init__ files (Study Guide ch. 3)
# DEPENDS ON:  every module in src/frugalia/tools/
# USED BY:     frugalia/main.py (import frugalia.tools)
# FUNCTIONS:
#   (imports only)
#     WHAT:  one `from frugalia.tools import (...)` listing all nine modules, marked with a
#            ruff "noqa F401" comment because the names are imported only for side effects.
#     WHY:   explicit list = you always know which tools the server exposes.
#     HOW:   one import line per tool module.
#     EDGE:  an import error in ONE tool stops the whole server - activate tools one at a time.
#     TEST:  manual: list tools with an MCP client after `make run-local`.
# NOTE ON TESTING DECORATED TOOLS:
#   Depending on the FastMCP version, @mcp.tool either returns your original function or a
#   FunctionTool object whose original function is in `.fn`. tests/conftest.py has a tiny
#   helper `plain(tool)` = getattr(tool, "fn", tool) so tests work with both.
# HOW TO ACTIVATE:
#   Uncomment one import per tool as you activate that tool (or run
#   uv run python scripts/uncomment_reference.py src/frugalia/tools/__init__.py at the end of M5).
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# from frugalia.tools import (  # noqa: F401  (imported for their @mcp.tool side effect)
#     analyze_rightsizing,
#     apply_resource_patch,
#     check_node_utilization,
#     check_nodepool_types,
#     detect_zombie_resources,
#     estimate_cost_savings,
#     get_kubernetes_resources,
#     get_prometheus_metrics,
#     identify_spot_candidates,
# )
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Activating all nine imports before the tool modules exist -> ImportError at startup.
# - Letting ruff "fix" (remove) these unused imports: keep the noqa: F401 comment.
# - Registering apply_resource_patch on a read-only server variant: only the operator agent
#   should be given that tool (kubernetes/agents/frugalia-operator.yaml).
# =====================================================================
