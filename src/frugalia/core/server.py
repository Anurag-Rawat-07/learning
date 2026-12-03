# =====================================================================
# FILE:        src/frugalia/core/server.py
# PURPOSE:     Creates the single shared FastMCP instance named "frugalia". Every tool module
#              imports `mcp` from here and decorates one function with @mcp.tool. Keeping the
#              instance in its own tiny module avoids circular imports.
# SRS:         FR-MCP-1, FR-MCP-3, NFR-TOK-1
# MILESTONE:   M4
# LEARN FIRST: what MCP is (tools, JSON schema, annotations), how FastMCP builds a tool from
#              a Python function (Study Guide ch. 6 "MCP"; Free Ed. ch. 5)
# DEPENDS ON:  fastmcp
# USED BY:     main.py, every file in tools/
# FUNCTIONS:
#   mcp = FastMCP("frugalia")
#     WHAT:  the server object; @mcp.tool registers tools on it, mcp.run() serves them.
#     WHY:   one instance shared by all modules = one MCP server with nine tools.
#     HOW:   FastMCP reads, for each decorated function:
#            1. the NAME (function name) -> the tool name the LLM calls;
#            2. the DOCSTRING -> the tool description the LLM reads to decide when to call it;
#            3. the TYPE HINTS (incl. Literal, pydantic Field(ge=, le=)) -> a JSON schema for
#               the arguments; FastMCP validates arguments BEFORE our code runs;
#            4. the RETURN type (a pydantic model) -> structured output serialized to JSON;
#            5. annotations={"readOnlyHint": True} / {"destructiveHint": True} -> hints that
#               clients such as kagent can show to humans or use for approval policies.
#            Sync functions are fine: FastMCP runs them in a worker thread.
#     EDGE:  raising fastmcp.exceptions.ToolError returns a clean error message to the LLM
#            (other exceptions are masked/logged depending on FastMCP settings).
#     TEST:  indirectly by every tool test (the decorated function stays callable in tests,
#            see the note in tools/__init__.py about `.fn`).
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/server.py
#   uv run python -c "from frugalia.core.server import mcp; print(mcp.name)"
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """The shared FastMCP server instance. Tools register on it with @mcp.tool."""
#
# from fastmcp import FastMCP
#
# # # The name shows up in MCP clients (kagent lists tools per server).
# # # instructions = a short server-level hint for the LLM (optional but cheap).
# mcp = FastMCP(
#     "frugalia",
#     instructions=(
#         "Frugalia FinOps tools for one Kubernetes cluster. All numbers are computed "
#         "deterministically; savings are estimates. Only apply_resource_patch writes, "
#         "and it needs a dry run plus human approval first."
#     ),
# )
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Creating a FastMCP() in each tool file: you end up with nine servers, eight never served.
# - Importing tools from server.py (tools import server) -> circular import.
# - Weak docstrings: the LLM only sees name + docstring + schema; vague text = wrong tool calls.
# - Returning huge dicts: every byte becomes LLM tokens (NFR-TOK-1, ~1,000 tokens max).
# =====================================================================
