# =====================================================================
# FILE:        tests/unit/test_zombies.py
# PURPOSE:     Tests detect_zombie_resources with faked list functions: the orphan PVC, idle
#              LoadBalancer and Released PV are found and priced (positive), and nothing is
#              reported when everything is mounted/ready/bound (negative).
# SRS:         FR-ZR-1, FR-ZR-2, FR-ZR-3, FR-ZR-4, FR-CE-2
# MILESTONE:   M5
# LEARN FIRST: see test_rightsizing.py
# DEPENDS ON:  src/frugalia/tools/detect_zombie_resources.py, tests/conftest.py factories
# USED BY:     make test / CI
# FUNCTIONS:
#   patch_cluster(monkeypatch, pvcs, mounted, services, ready, pvs)   helper that fakes all
#                                                                     k8s_client list functions.
#   test_finds_zombies     old-reports-data (0.21), legacy-api (18.25), pv-1 (0.43), total 18.89,
#                          mounted / ignored / too-new PVCs NOT reported, advice says never deletes.
#   test_nothing_to_report all clean -> empty lists, total 0.0.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_zombies.py
#   uv run pytest tests/unit/test_zombies.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the detect_zombie_resources tool."""
#
# from frugalia.core import k8s_client
# from frugalia.tools.detect_zombie_resources import detect_zombie_resources
# from tests.conftest import make_pv, make_pvc, make_service, plain
#
#
# def patch_cluster(monkeypatch, pvcs, mounted, services, ready, pvs):
#     """Replace every k8s_client function the tool calls."""
#     monkeypatch.setattr(k8s_client, "list_pvcs", lambda ns: pvcs)
#     monkeypatch.setattr(k8s_client, "mounted_pvcs", lambda ns: mounted)
#     monkeypatch.setattr(k8s_client, "list_services", lambda ns: services)
#     monkeypatch.setattr(k8s_client, "has_ready_endpoints", lambda ns, name: name in ready)
#     monkeypatch.setattr(k8s_client, "list_pvs", lambda: pvs)
#
#
# def test_finds_zombies(monkeypatch, fake_settings):
#     pvcs = [
#         make_pvc("old-reports-data", size="5Gi"),
#         make_pvc("data-db", phase="Bound"),
#         make_pvc("ignored", annotations={"frugalia.io/ignore": "true"}),
#         make_pvc("fresh", age_days=0),
#     ]
#     services = [make_service("legacy-api", selector={"app": "legacy-api"}),
#                 make_service("web", selector={"app": "web"}),
#                 make_service("internal", type_="ClusterIP")]
#     pvs = [make_pv("pv-1", phase="Released", size="10Gi"), make_pv("pv-2", phase="Bound")]
#     patch_cluster(monkeypatch, pvcs, {("demo", "data-db")}, services, {"web"}, pvs)
#
#     report = plain(detect_zombie_resources)("demo")
#
#     assert [p.name for p in report.unused_pvcs] == ["old-reports-data"]
#     assert report.unused_pvcs[0].monthly_usd == 0.21
#     assert [lb.name for lb in report.idle_loadbalancers] == ["legacy-api"]
#     assert report.idle_loadbalancers[0].monthly_usd == 18.25
#     assert [pv.name for pv in report.released_pvs] == ["pv-1"]
#     assert report.total_monthly_usd == 18.89  # 0.21 + 18.25 + 0.43
#     assert "never deletes" in report.advice
#
#
# def test_nothing_to_report(monkeypatch, fake_settings):
#     patch_cluster(monkeypatch, [make_pvc("data", phase="Bound")], {("demo", "data")},
#                   [make_service("web", selector={"app": "web"})], {"web"}, [make_pv("pv", phase="Bound")])
#     report = plain(detect_zombie_resources)("demo")
#     assert report.unused_pvcs == [] and report.idle_loadbalancers == [] and report.released_pvs == []
#     assert report.total_monthly_usd == 0.0
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Faking has_ready_endpoints with a 1-argument lambda: the tool passes (ns, name).
# - Forgetting a "should NOT be reported" PVC in the positive test: you only test half the logic.
# =====================================================================
