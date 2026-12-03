# =====================================================================
# FILE:        tests/integration/test_k3d_lab.py
# PURPOSE:     Calls the real tools against the running k3d lab (through your kubeconfig and
#              the Prometheus port-forward) and checks the deliberately wasteful demo workloads
#              are detected. Skipped unless K3D=1.
# SRS:         NFR-TEST-3, FR-LAB-2, acceptance criteria of FR-RS/FR-ZR/FR-SP/FR-BP
# MILESTONE:   M5 (run after the lab has >= 3 days of data; zombies after >= 1 day)
# LEARN FIRST: pytest markers and skipif, integration vs unit tests (Study Guide ch. 3)
# DEPENDS ON:  the lab (make lab-up), make port-forward (Prometheus :9090), activated tools,
#              kube context k3d-frugalia, .env with PROMETHEUS_URL=http://localhost:9090
# USED BY:     you: K3D=1 uv run pytest -m integration -q
# FUNCTIONS:
#   test_rightsizing_finds_checkout     checkout row exists and has a positive saving.
#   test_no_requests_app_noted          no-requests row carries the "no requests set" note.
#   test_zombies_found                  old-reports-data and legacy-api are reported.
#   test_spot_candidate_found           web-frontend is a candidate.
#   test_node_utilization_runs          one row per node, ratios in 0..1.
#     EDGE:  young lab -> rightsizing rows are skipped as "younger than 3 days"; for a quick
#            check export MIN_AGE_DAYS=0 before running (then unset it).
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/integration/test_k3d_lab.py
#   K3D=1 uv run pytest -m integration -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Integration tests against the real k3d lab (K3D=1)."""
#
# import os
#
# import pytest
#
# from frugalia.tools.analyze_rightsizing import analyze_rightsizing
# from frugalia.tools.check_node_utilization import check_node_utilization
# from frugalia.tools.detect_zombie_resources import detect_zombie_resources
# from frugalia.tools.identify_spot_candidates import identify_spot_candidates
# from tests.conftest import plain
#
# pytestmark = [
#     pytest.mark.integration,
#     pytest.mark.skipif(os.environ.get("K3D") != "1", reason="needs the k3d lab: run with K3D=1"),
# ]
#
#
# def test_rightsizing_finds_checkout():
#     report = plain(analyze_rightsizing)("demo", 3)
#     rows = {r.workload: r for r in report.rows}
#     assert "checkout" in rows, f"skipped: {report.skipped}"
#     assert rows["checkout"].monthly_saving_usd > 0
#
#
# def test_no_requests_app_noted():
#     report = plain(analyze_rightsizing)("demo", 3)
#     notes = [n for r in report.rows if r.workload == "no-requests" for n in r.notes]
#     assert any("no requests" in n for n in notes), f"skipped: {report.skipped}"
#
#
# def test_zombies_found():
#     report = plain(detect_zombie_resources)("demo")
#     assert "legacy-api" in [lb.name for lb in report.idle_loadbalancers]
#     assert "old-reports-data" in [p.name for p in report.unused_pvcs]  # needs PVC age >= 1 day
#
#
# def test_spot_candidate_found():
#     candidates = {c.deployment: c for c in plain(identify_spot_candidates)("demo")}
#     assert candidates["web-frontend"].candidate is True
#
#
# def test_node_utilization_runs():
#     rows = plain(check_node_utilization)(0.4)
#     assert len(rows) >= 4  # 1 server + 3 agents
#     assert all(0 <= r.cpu_requested_ratio <= 1.5 for r in rows)
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running without the Prometheus port-forward: httpx.ConnectError after 3 retries.
# - Running against a non-lab context: tools only READ here, but always check the context.
# - Expecting results on day one: rightsizing needs history; zombies need a 1-day-old PVC.
# =====================================================================
