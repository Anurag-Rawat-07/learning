# =====================================================================
# FILE:        src/frugalia/core/pricing.py
# PURPOSE:     Deterministic cost math. Converts CPU/memory requests, disk sizes and load
#              balancers into USD per month using config/pricing.yaml. The LLM never does
#              arithmetic: every dollar figure Frugalia shows comes from these functions.
# SRS:         FR-CE-1, FR-CE-2, FR-CE-3, NFR-ACC-1
# MILESTONE:   M3
# LEARN FIRST: request-based cost allocation (you pay for what you RESERVE, not what you use),
#              GB vs GiB, rounding money (Study Guide ch. 5 "FinOps basics"; Free Ed. ch. 3)
# DEPENDS ON:  yaml, frugalia.config.get_settings, frugalia.core.k8s_client.parse_mem
# USED BY:     analyze_rightsizing, identify_spot_candidates, detect_zombie_resources,
#              tests/unit/test_pricing.py
# FUNCTIONS:
#   load_prices() -> dict[str, float]
#     WHAT:  reads pricing.yaml once (lru_cache).   TEST: test_pricing.py (via fake_settings).
#   monthly_cost(cpu_cores, mem_bytes, replicas=1, spot=False) -> float
#     WHAT:  (cores*cpu_price + GB*ram_price) * hours_per_month * replicas, rounded to cents.
#     WHY:   one formula for every tool, so rightsizing/spot/savings numbers are consistent.
#     HOW:   1. pick on-demand or spot prices  2. mem_bytes / 1e9 -> GB (OpenCost prices RAM
#            per GB = 10^9 bytes, NOT per GiB = 2^30)  3. multiply  4. round(..., 2).
#     EDGE:  replicas=0 -> 0.0; negative inputs are not expected (requests are >= 0).
#     TEST:  test_pricing.py: 1 core + 1 GB x 2 replicas == 52.34; spot < on-demand.
#   pvc_monthly_cost(size: str) -> float
#     WHAT:  "5Gi" -> 5.37 GB * 0.04 = 0.21 USD/month.   EDGE: "" -> 0.0.
#   lb_monthly_cost() -> float
#     WHAT:  lb_hour * hours_per_month = 0.025 * 730 = 18.25.
# WORKED EXAMPLE (on-demand, pinned by test_pricing.py):
#   1 core, 1 GB (1e9 bytes), 2 replicas:
#     per hour per replica = 1 * 0.031611 + 1 * 0.004237 = 0.035848 USD
#     per month            = 0.035848 * 730 * 2 = 52.33808 -> 52.34 USD
#   Same on spot: (0.006655 + 0.000892) * 730 * 2 = 11.01862 -> 11.02 USD
#   checkout demo (1 core, 1Gi = 1.073741824 GB, 2 replicas):
#     (0.031611 + 1.073741824 * 0.004237) * 730 * 2 = 52.79 USD
#   after rightsizing to 150m / 256Mi (0.268435456 GB):
#     (0.15 * 0.031611 + 0.268435456 * 0.004237) * 730 * 2 = 8.58 USD  -> saving 44.21 USD
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/pricing.py
#   uv run pytest tests/unit/test_pricing.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Turn resource requests into monthly USD using config/pricing.yaml."""
#
# import functools
#
# import yaml
#
# from frugalia.config import get_settings
# from frugalia.core.k8s_client import parse_mem
#
# BYTES_PER_GB = 1e9  # OpenCost prices RAM and storage per GB (decimal), not per GiB
#
#
# @functools.lru_cache(maxsize=1)
# def load_prices() -> dict[str, float]:
#     """Read pricing.yaml once and return {key: price}."""
#     with open(get_settings().pricing_file, encoding="utf-8") as f:
#         return {key: float(value) for key, value in yaml.safe_load(f).items()}
#
#
# def monthly_cost(cpu_cores: float, mem_bytes: float, replicas: int = 1, spot: bool = False) -> float:
#     """Monthly USD for `replicas` copies of a pod requesting cpu_cores and mem_bytes."""
#     prices = load_prices()
#     cpu_price = prices["spot_cpu_core_hour"] if spot else prices["cpu_core_hour"]
#     ram_price = prices["spot_ram_gb_hour"] if spot else prices["ram_gb_hour"]
#     per_hour = cpu_cores * cpu_price + (mem_bytes / BYTES_PER_GB) * ram_price
#     return round(per_hour * prices["hours_per_month"] * replicas, 2)
#
#
# def pvc_monthly_cost(size: str) -> float:
#     """Monthly USD for a disk of the given Kubernetes size ('5Gi')."""
#     gigabytes = parse_mem(size) / BYTES_PER_GB
#     return round(gigabytes * load_prices()["storage_gb_month"], 2)
#
#
# def lb_monthly_cost() -> float:
#     """Monthly USD for one cloud load balancer."""
#     prices = load_prices()
#     return round(prices["lb_hour"] * prices["hours_per_month"], 2)
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Dividing bytes by 1024**3: that is GiB; OpenCost's RAM price is per GB -> 7% too high.
# - Rounding intermediate values (per hour) instead of only the final monthly number.
# - Pricing USAGE instead of REQUESTS: Kubernetes reserves (and clouds bill) requested capacity.
# - Forgetting `replicas`: a 3-replica deployment costs three times one pod.
# =====================================================================
