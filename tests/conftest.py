# =====================================================================
# FILE:        tests/conftest.py
# PURPOSE:     Shared test helpers. A fake_settings fixture (test secret, temp audit log, a
#              temp pricing file with the official lab prices), tiny factories that imitate
#              Kubernetes objects with types.SimpleNamespace, fake_samples() for Prometheus
#              results, and plain() to unwrap FastMCP-decorated tools.
# SRS:         NFR-TEST-1, NFR-TEST-2
# MILESTONE:   M3
# LEARN FIRST: pytest fixtures, monkeypatch (setenv, setattr), tmp_path, SimpleNamespace
#              (Study Guide ch. 3 "Testing")
# DEPENDS ON:  frugalia.config.get_settings, frugalia.core.pricing.load_prices,
#              frugalia.core.prometheus_client.load_queries, frugalia.core.models.Sample
# USED BY:     every file in tests/unit/
# FUNCTIONS:
#   plain(tool) -> callable
#     WHAT:  getattr(tool, "fn", tool). WHY: some FastMCP versions return a FunctionTool from
#            @mcp.tool; the original function is then in `.fn`.
#   fake_settings (fixture) -> Settings
#     WHAT:  sets env vars (APPROVAL_SECRET, AUDIT_LOG_PATH, PRICING_FILE, QUERIES_FILE),
#            writes a pricing file to tmp_path, clears the lru_caches, yields get_settings().
#     WHY:   modules do `from frugalia.config import get_settings`, so replacing the function
#            on the config module would NOT reach them. Changing the environment and clearing
#            the cache works for every import style. monkeypatch undoes the env changes.
#     EDGE:  env vars beat values in a local .env, so your .env cannot break unit tests.
#   make_container / make_deployment / make_pod / make_pvc / make_pv / make_service /
#   make_node / make_pdb -> SimpleNamespace
#     WHAT:  only the attributes our code reads (metadata.name, spec.replicas, ...).
#     WHY:   real V1* objects need many required fields; SimpleNamespace is short and obvious.
#   fake_samples(values: dict[(pod, container), float]) -> list[Sample]
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/conftest.py
#   (activate together with your first unit test, e.g. test_quantities.py)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Shared fixtures and object factories for unit tests."""
#
# import datetime as dt
# from pathlib import Path
# from types import SimpleNamespace
#
# import pytest
# import yaml
#
# from frugalia.config import get_settings
# from frugalia.core.models import Sample
#
# ROOT = Path(__file__).resolve().parent.parent
# MI = 1024 * 1024
#
# # # The official lab prices (same as config/pricing.yaml). Written to a temp file so unit
# # # tests do not depend on whether config/pricing.yaml has been activated yet.
# LAB_PRICES = {
#     "cpu_core_hour": 0.031611, "ram_gb_hour": 0.004237,
#     "spot_cpu_core_hour": 0.006655, "spot_ram_gb_hour": 0.000892,
#     "storage_gb_month": 0.04, "lb_hour": 0.025, "hours_per_month": 730,
# }
#
#
# def plain(tool):
#     """Return the original Python function behind an @mcp.tool object."""
#     return getattr(tool, "fn", tool)
#
#
# def clear_caches() -> None:
#     """Forget cached settings, prices and queries."""
#     from frugalia.core.pricing import load_prices
#     from frugalia.core.prometheus_client import load_queries
#
#     get_settings.cache_clear()
#     load_prices.cache_clear()
#     load_queries.cache_clear()
#
#
# @pytest.fixture
# def fake_settings(monkeypatch, tmp_path):
#     """Settings with a test secret, temp audit log and temp pricing file."""
#     pricing = tmp_path / "pricing.yaml"
#     pricing.write_text(yaml.safe_dump(LAB_PRICES))
#     monkeypatch.setenv("APPROVAL_SECRET", "test-secret")
#     monkeypatch.setenv("AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
#     monkeypatch.setenv("PRICING_FILE", str(pricing))
#     monkeypatch.setenv("QUERIES_FILE", str(ROOT / "config" / "queries.yaml"))
#     monkeypatch.setenv("PROTECTED_NAMESPACES", "kube-system,monitoring,kagent,opencost")
#     clear_caches()
#     yield get_settings()
#     clear_caches()
#
#
# # # ---------- Kubernetes object factories ----------
# def created(age_days: int) -> dt.datetime:
#     """A timezone-aware creation timestamp `age_days` ago."""
#     return dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=age_days, minutes=1)
#
#
# def make_container(name: str, cpu: str | None = None, mem: str | None = None) -> SimpleNamespace:
#     """Container with optional requests."""
#     requests = {k: v for k, v in {"cpu": cpu, "memory": mem}.items() if v}
#     return SimpleNamespace(name=name, resources=SimpleNamespace(requests=requests or None, limits=None))
#
#
# def pvc_volume(claim: str) -> SimpleNamespace:
#     """A pod volume that mounts a PVC."""
#     return SimpleNamespace(persistent_volume_claim=SimpleNamespace(claim_name=claim), host_path=None)
#
#
# def make_deployment(name: str, ns: str = "demo", replicas: int = 2, containers: list | None = None,
#                     age_days: int = 10, volumes: list | None = None, grace: int | None = None,
#                     tolerations: list | None = None) -> SimpleNamespace:
#     """Deployment whose selector and pod labels are {"app": name}."""
#     labels = {"app": name}
#     pod_spec = SimpleNamespace(containers=containers or [make_container("app", "100m", "128Mi")],
#                                volumes=volumes, termination_grace_period_seconds=grace,
#                                tolerations=tolerations)
#     return SimpleNamespace(
#         metadata=SimpleNamespace(name=name, namespace=ns, labels=labels, creation_timestamp=created(age_days)),
#         spec=SimpleNamespace(replicas=replicas, selector=SimpleNamespace(match_labels=labels),
#                              template=SimpleNamespace(metadata=SimpleNamespace(labels=labels), spec=pod_spec)),
#         status=SimpleNamespace(ready_replicas=replicas),
#     )
#
#
# def make_pod(name: str, ns: str = "demo", labels: dict | None = None, claims: tuple = ()) -> SimpleNamespace:
#     """Running pod, optionally mounting PVCs by claim name."""
#     return SimpleNamespace(
#         metadata=SimpleNamespace(name=name, namespace=ns, labels=labels or {}, creation_timestamp=created(1)),
#         spec=SimpleNamespace(volumes=[pvc_volume(c) for c in claims], containers=[], node_name="node-a"),
#         status=SimpleNamespace(phase="Running"),
#     )
#
#
# def make_pvc(name: str, ns: str = "demo", size: str = "5Gi", phase: str = "Pending",
#              age_days: int = 10, annotations: dict | None = None) -> SimpleNamespace:
#     """PersistentVolumeClaim."""
#     return SimpleNamespace(
#         metadata=SimpleNamespace(name=name, namespace=ns, annotations=annotations,
#                                  creation_timestamp=created(age_days)),
#         spec=SimpleNamespace(resources=SimpleNamespace(requests={"storage": size})),
#         status=SimpleNamespace(phase=phase),
#     )
#
#
# def make_pv(name: str, phase: str = "Released", size: str = "10Gi", claim_ns: str = "demo") -> SimpleNamespace:
#     """PersistentVolume with a claimRef pointing at claim_ns."""
#     return SimpleNamespace(
#         metadata=SimpleNamespace(name=name),
#         spec=SimpleNamespace(capacity={"storage": size}, claim_ref=SimpleNamespace(namespace=claim_ns)),
#         status=SimpleNamespace(phase=phase),
#     )
#
#
# def make_service(name: str, ns: str = "demo", type_: str = "LoadBalancer",
#                  selector: dict | None = None) -> SimpleNamespace:
#     """Service of the given type."""
#     return SimpleNamespace(
#         metadata=SimpleNamespace(name=name, namespace=ns, creation_timestamp=created(10)),
#         spec=SimpleNamespace(type=type_, selector=selector),
#     )
#
#
# def make_node(name: str, labels: dict | None = None) -> SimpleNamespace:
#     """Node with labels."""
#     return SimpleNamespace(metadata=SimpleNamespace(name=name, labels=labels or {}))
#
#
# def make_pdb(match_labels: dict | None) -> SimpleNamespace:
#     """PodDisruptionBudget selecting match_labels."""
#     return SimpleNamespace(spec=SimpleNamespace(selector=SimpleNamespace(match_labels=match_labels)))
#
#
# def fake_samples(values: dict[tuple[str, str], float]) -> list[Sample]:
#     """{(pod, container): value} -> Prometheus Samples."""
#     return [Sample(labels={"pod": pod, "container": container}, value=value)
#             for (pod, container), value in values.items()]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - monkeypatch.setattr(config, "get_settings", ...): modules that imported the function
#   directly keep the old one. Use env vars + cache_clear (as above).
# - Forgetting clear_caches() after the test: the next test sees this test's settings.
# - Naive datetimes in factories: age_days() subtracts from an aware "now" -> TypeError.
# - Building huge fake objects: add an attribute only when the code under test reads it.
# =====================================================================
