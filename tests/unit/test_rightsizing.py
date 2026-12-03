# =====================================================================
# FILE:        tests/unit/test_rightsizing.py
# PURPOSE:     Tests analyze_rightsizing end to end with a faked cluster and faked Prometheus:
#              the checkout recommendation (150m / 256Mi) and its saving (44.21 USD), the
#              OOMKilled and too-young skips, and the protected-namespace refusal.
# SRS:         FR-RS-1, FR-RS-2, FR-RS-3, FR-RS-4, FR-RS-5, FR-CE-1
# MILESTONE:   M5
# LEARN FIRST: monkeypatch.setattr on a module attribute (Study Guide ch. 3 "Testing")
# DEPENDS ON:  src/frugalia/tools/analyze_rightsizing.py, k8s_client.deployment_requests and
#              prometheus_client.run_named (both replaced), tests/conftest.py
# USED BY:     make test / CI
# FUNCTIONS:
#   fake_cluster (fixture)          replaces deployment_requests and run_named with fakes.
#   test_checkout_recommendation    max of two pods (0.12 cores, 180Mi) -> 150m / 256Mi, 44.21 USD.
#   test_oom_killed_skipped         worker/app skipped with "OOMKilled".
#   test_young_deployment_skipped   young/app skipped with "younger".
#   test_protected_namespace_raises ToolError for kube-system.
#   test_rows_sorted_and_total      total equals the sum of rows.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_rightsizing.py
#   uv run pytest tests/unit/test_rightsizing.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the analyze_rightsizing tool."""
#
# import pytest
# from fastmcp.exceptions import ToolError
#
# from frugalia.core import k8s_client, prometheus_client
# from frugalia.tools.analyze_rightsizing import analyze_rightsizing
# from tests.conftest import fake_samples, plain
#
# MI = 1024 * 1024
#
# DEPLOYMENTS = {
#     "checkout": {"replicas": 2, "age_days": 10, "pods": ["checkout-a", "checkout-b"],
#                  "containers": {"nginx": (1.0, 1024 * MI)}},
#     "worker": {"replicas": 1, "age_days": 10, "pods": ["worker-a"],
#                "containers": {"app": (0.5, 512 * MI)}},
#     "young": {"replicas": 1, "age_days": 1, "pods": ["young-a"],
#               "containers": {"app": (1.0, 1024 * MI)}},
# }
#
# METRICS = {
#     "cpu_p95": fake_samples({("checkout-a", "nginx"): 0.12, ("checkout-b", "nginx"): 0.10,
#                              ("worker-a", "app"): 0.1, ("young-a", "app"): 0.01}),
#     "mem_p99": fake_samples({("checkout-a", "nginx"): 180 * MI, ("checkout-b", "nginx"): 100 * MI,
#                              ("worker-a", "app"): 100 * MI, ("young-a", "app"): 10 * MI}),
#     "oom_killed": fake_samples({("worker-a", "app"): 1.0}),
#     "throttling": [],
# }
#
#
# @pytest.fixture
# def fake_cluster(monkeypatch, fake_settings):
#     monkeypatch.setattr(k8s_client, "deployment_requests", lambda ns: DEPLOYMENTS)
#     monkeypatch.setattr(prometheus_client, "run_named", lambda name, ns="", days=7: METRICS[name])
#
#
# def test_checkout_recommendation(fake_cluster):
#     report = plain(analyze_rightsizing)("demo", 7)
#     row = report.rows[0]
#     assert row.workload == "checkout"
#     assert row.cpu_p95 == pytest.approx(0.12)  # max of the two pods
#     assert row.cpu_recommended == pytest.approx(0.15)  # 0.12 * 1.2 = 0.144 -> 150m
#     assert row.mem_recommended == 256 * MI  # 180Mi * 1.3 = 234Mi -> 256Mi
#     assert row.monthly_saving_usd == pytest.approx(44.21, abs=0.01)  # 52.79 - 8.58
#
#
# def test_oom_killed_skipped(fake_cluster):
#     report = plain(analyze_rightsizing)("demo", 7)
#     assert "OOMKilled" in report.skipped["worker/app"]
#     assert all(r.workload != "worker" for r in report.rows)
#
#
# def test_young_deployment_skipped(fake_cluster):
#     report = plain(analyze_rightsizing)("demo", 7)
#     assert "younger" in report.skipped["young/app"]
#
#
# def test_protected_namespace_raises(fake_cluster):
#     with pytest.raises(ToolError):
#         plain(analyze_rightsizing)("kube-system", 7)
#
#
# def test_rows_sorted_and_total(fake_cluster):
#     report = plain(analyze_rightsizing)("demo", 7)
#     savings = [r.monthly_saving_usd for r in report.rows]
#     assert savings == sorted(savings, reverse=True)
#     assert report.total_monthly_saving_usd == pytest.approx(sum(savings))
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Faking run_named with a signature that lacks `days`: the tool passes it -> TypeError.
# - Asserting on rows[0] without checking sort order first.
# - Forgetting fake_settings: the tool would read your real .env and pricing file.
# =====================================================================
