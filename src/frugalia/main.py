# =====================================================================
# FILE:        src/frugalia/main.py
# PURPOSE:     Entry point of frugalia-mcp. Sets up logging, imports the tools package so all
#              nine @mcp.tool functions register on the shared FastMCP instance, then serves
#              MCP over Streamable HTTP on 0.0.0.0:8000 (path /mcp).
# SRS:         FR-MCP-1, FR-MCP-2
# MILESTONE:   M4
# LEARN FIRST: MCP transports (stdio vs Streamable HTTP), import side effects for registration
#              (Free Ed. ch. 5 "frugalia-mcp"; Study Guide ch. 6 "MCP")
# DEPENDS ON:  frugalia.log.setup_logging, frugalia.core.server.mcp, frugalia.tools
# USED BY:     Dockerfile CMD (python -m frugalia.main), Makefile run-local
# FUNCTIONS:
#   main() -> None
#     WHAT:  configures logging, registers tools, starts the HTTP server (blocks forever).
#     WHY:   one obvious start function; importing tools inside main() keeps `import
#            frugalia.main` cheap and side-effect free for tests.
#     HOW:   1. setup_logging()  2. import frugalia.tools (runs every @mcp.tool)
#            3. mcp.run(transport="http", host="0.0.0.0", port=8000).
#     EDGE:  port 8000 already in use -> OSError at startup (stop the other process).
#     TEST:  manual: `make run-local`, then list tools with an MCP client (e.g. MCP Inspector).
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/main.py
#   (needs core/server.py and tools/__init__.py active first) then `make run-local`.
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Start the frugalia MCP server (Streamable HTTP on :8000/mcp)."""
#
# from frugalia.core.server import mcp
# from frugalia.log import get_logger, setup_logging
#
#
# def main() -> None:
#     """Configure logging, register all tools and serve MCP over HTTP."""
#     setup_logging()
#     # # Importing the package runs each tool module, and each module's @mcp.tool decorator
#     # # adds its function to the shared `mcp` object. The import is "unused" on purpose.
#     import frugalia.tools  # noqa: F401
#
#     get_logger(__name__).info("starting frugalia-mcp on 0.0.0.0:8000/mcp")
#     # # transport="http" = Streamable HTTP (one POST endpoint, /mcp by default).
#     # # host 0.0.0.0 so the Kubernetes Service can reach the container (127.0.0.1 would not).
#     mcp.run(transport="http", host="0.0.0.0", port=8000)
#
#
# if __name__ == "__main__":
#     main()
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - host="127.0.0.1" inside a container: the pod is Running but the Service gets "connection refused".
# - Forgetting `import frugalia.tools`: the server starts with zero tools.
# - Using transport="stdio" in Kubernetes: kagent's RemoteMCPServer expects HTTP.
# - Running with `python src/frugalia/main.py`: use `python -m frugalia.main` so imports resolve.
# =====================================================================
