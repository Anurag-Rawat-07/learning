# =====================================================================
# FILE:        src/frugalia/core/opencost_client.py
# PURPOSE:     Optional cross-check against OpenCost: total cost per namespace (or other
#              aggregate) over a window. Frugalia's own estimates come from pricing.py; this
#              lets you verify they are in the same ballpark as OpenCost's allocation model.
# SRS:         FR-DATA-4 (optional cross-check)
# MILESTONE:   M2 (try it manually), M5 (optional use)
# LEARN FIRST: OpenCost allocation API (window, aggregate), cost allocation concepts
#              (Free Ed. ch. 3 "OpenCost"; Study Guide ch. 5 "FinOps basics")
# DEPENDS ON:  httpx, frugalia.config.get_settings
# USED BY:     optional - a future tool or a manual check; agents use the OpenCost MCP server
#              (get_allocation_costs) directly for the same purpose
# FUNCTIONS:
#   allocation(window: str = "7d", aggregate: str = "namespace") -> dict[str, float]
#     WHAT:  {name: totalCost} from GET {opencost_url}/allocation/compute.
#     WHY:   one independent number to sanity-check pricing.yaml (FR-DATA-4).
#     HOW:   1. httpx.get(url, params={window, aggregate, accumulate: "true"}, timeout=30)
#            2. raise_for_status  3. body["data"] is a list of {name: {..., "totalCost": x}}
#            4. merge the dicts and round each totalCost to 2 decimals.
#     EDGE:  empty data (OpenCost just installed) -> {}; "__idle__" row kept (shows idle cost).
#     TEST:  manual against the lab (M2): compare with `kubectl cost` / the OpenCost UI.
# NOTE:  the path /allocation/compute and the response shape have changed between OpenCost
#        versions. Verify with: curl "http://localhost:9003/allocation/compute?window=1d&aggregate=namespace"
#        (or /model/allocation/compute via the UI port) for YOUR installed version.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/opencost_client.py
#   uv run python -c "from frugalia.core.opencost_client import allocation; print(allocation('1d'))"
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Optional OpenCost allocation cross-check."""
#
# import httpx
#
# from frugalia.config import get_settings
#
#
# def allocation(window: str = "7d", aggregate: str = "namespace") -> dict[str, float]:
#     """Return {name: totalCost} for the window, aggregated by namespace/controller/etc."""
#     url = f"{get_settings().opencost_url}/allocation/compute"
#     params = {"window": window, "aggregate": aggregate, "accumulate": "true"}
#     response = httpx.get(url, params=params, timeout=30)
#     response.raise_for_status()
#     # # With accumulate=true, "data" is a list with ONE dict: {name: allocation, ...}.
#     costs: dict[str, float] = {}
#     for block in response.json().get("data") or []:
#         for name, item in (block or {}).items():
#             costs[name] = round(float(item.get("totalCost", 0.0)), 2)
#     return costs
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Expecting numbers immediately: OpenCost needs ~10-20 minutes of Prometheus data.
# - Comparing a 7d OpenCost window with a MONTHLY Frugalia estimate (multiply by 730/168).
# - Using port 9090 (OpenCost UI) instead of 9003 (API) - see scripts/port-forward.sh.
# =====================================================================
