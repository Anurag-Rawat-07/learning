# =====================================================================
# FILE:        src/frugalia/core/prometheus_client.py
# PURPOSE:     Runs PromQL against the Prometheus HTTP API and returns small typed Samples.
#              Tools never send raw PromQL: they call run_named("cpu_p95", ns, days), which
#              picks a template from config/queries.yaml, validates the namespace and fills
#              the placeholders.
# SRS:         FR-DATA-2, NFR-REL-1, NFR-SEC-4
# MILESTONE:   M4
# LEARN FIRST: Prometheus HTTP API /api/v1/query (instant query, resultType "vector"),
#              retries with backoff, regex validation (Study Guide ch. 4 "Prometheus & PromQL")
# DEPENDS ON:  httpx, yaml, frugalia.config.get_settings, frugalia.core.models.Sample, frugalia.log
# USED BY:     tools analyze_rightsizing, get_prometheus_metrics, check_node_utilization;
#              unit tests monkeypatch run_named / query
# FUNCTIONS:
#   load_queries() -> dict[str, str]
#     WHAT:  reads queries.yaml once (lru_cache).   EDGE: missing file -> FileNotFoundError at
#            first use, with the path in the message.   TEST: integration test.
#   query(promql: str) -> list[Sample]
#     WHAT:  GET {prometheus_url}/api/v1/query?query=...; returns one Sample per result series.
#     WHY:   one place for timeouts, retries and response checking.
#     HOW:   1. up to 3 attempts  2. httpx.get(timeout=30) + raise_for_status
#            3. body["status"] must be "success" else RuntimeError
#            4. map body["data"]["result"] -> Sample(labels=metric, value=float(value[1])).
#     EDGE:  TransportError (connection refused, timeout) -> sleep 2s, 4s, then re-raise;
#            HTTP 4xx/5xx (bad PromQL) -> no retry (retrying cannot fix it);
#            value "NaN" -> float("nan"); callers skip NaN.
#     TEST:  integration; unit tests monkeypatch it.
#   run_named(name: str, ns: str = "", days: int = 7) -> list[Sample]
#     WHAT:  fill a named template and run it.
#     HOW:   1. unknown name -> ValueError  2. ns must match ^[a-z0-9-]*$ else ValueError
#            3. promql = template.replace("{ns}", ns).replace("{days}", str(days))  4. query().
#     EDGE:  ns='demo"} or vector(1) #' is rejected by the regex (PromQL injection, NFR-SEC-4).
#     TEST:  test_rightsizing.py monkeypatches it; a small unit case can assert ValueError.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/core/prometheus_client.py
#   with port-forward running: uv run python -c "from frugalia.core.prometheus_client import run_named; print(run_named('node_cpu_requested_ratio'))"
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Small, synchronous Prometheus client with named query templates."""
#
# import functools
# import re
# import time
#
# import httpx
# import yaml
#
# from frugalia.config import get_settings
# from frugalia.core.models import Sample
# from frugalia.log import get_logger
#
# log = get_logger(__name__)
#
# # # Kubernetes namespace names are lowercase letters, digits and '-'. Empty is allowed
# # # for templates without {ns}. Anything else could inject PromQL.
# NS_PATTERN = re.compile(r"^[a-z0-9-]*$")
# MAX_ATTEMPTS = 3
#
#
# @functools.lru_cache(maxsize=1)
# def load_queries() -> dict[str, str]:
#     """Read config/queries.yaml once and return {name: template}."""
#     with open(get_settings().queries_file, encoding="utf-8") as f:
#         return yaml.safe_load(f)
#
#
# def to_samples(result: list[dict]) -> list[Sample]:
#     """Convert the API's result list into Samples.
#
#     Each item looks like {"metric": {"pod": "x"}, "value": [1717171717.0, "0.12"]}.
#     The value is a STRING in the JSON (so NaN/Inf can be represented).
#     """
#     return [Sample(labels=item["metric"], value=float(item["value"][1])) for item in result]
#
#
# def query(promql: str) -> list[Sample]:
#     """Run an instant query, retrying transport errors up to 3 times."""
#     url = f"{get_settings().prometheus_url}/api/v1/query"
#     for attempt in range(1, MAX_ATTEMPTS + 1):
#         try:
#             response = httpx.get(url, params={"query": promql}, timeout=30)
#             response.raise_for_status()  # 400 = bad PromQL, 503 = Prometheus starting
#             break
#         except httpx.TransportError as exc:
#             log.warning(f"prometheus attempt {attempt} failed: {exc}")
#             if attempt == MAX_ATTEMPTS:
#                 raise
#             time.sleep(2 * attempt)  # 2s, then 4s
#     body = response.json()
#     if body.get("status") != "success":
#         raise RuntimeError(f"prometheus error: {body.get('error', 'unknown')}")
#     return to_samples(body["data"]["result"])
#
#
# def run_named(name: str, ns: str = "", days: int = 7) -> list[Sample]:
#     """Run a named template from queries.yaml with {ns} and {days} filled in."""
#     queries = load_queries()
#     if name not in queries:
#         raise ValueError(f"unknown query '{name}'. Known: {sorted(queries)}")
#     if not NS_PATTERN.match(ns):
#         raise ValueError(f"invalid namespace '{ns}'")
#     # # str.replace, NOT str.format: PromQL label matchers use { } too (see queries.yaml).
#     promql = queries[name].replace("{ns}", ns).replace("{days}", str(int(days)))
#     return query(promql)
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Retrying on HTTP 400: bad PromQL will never succeed; only retry TransportError.
# - Forgetting float(): Prometheus returns values as strings ("0.12").
# - Building PromQL with f-strings from LLM input -> injection. Always validate ns first.
# - Using /api/v1/query_range: returns matrices (many points) and blows the token budget.
#   We use subqueries inside an instant query instead.
# =====================================================================
