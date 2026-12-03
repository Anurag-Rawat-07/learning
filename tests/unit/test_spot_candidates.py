# =====================================================================
# FILE:        tests/unit/test_spot_candidates.py
# PURPOSE:     Tests identify_spot_candidates (web-frontend passes all checks; a 1-replica
#              deployment with a PVC fails) and check_nodepool_types (pools and spot flag).
# SRS:         FR-SP-1, FR-SP-2, FR-SP-3, FR-SP-4
# MILESTONE:   M5
# LEARN FIRST: see test_rightsizing.py
# DEPENDS ON:  src/frugalia/tools/identify_spot_candidates.py, check_nodepool_types.py,
#              tests/conftest.py factories
# USED BY:     make test / CI
# FUNCTIONS:
#   test_web_frontend_is_candidate     candidate True, failed [], saving 9.77.
#   test_stateful_single_replica_not   candidate False, stateless + replicas_ge_2 failed, saving 0.
#   test_grace_zero_is_fast            terminationGracePeriodSeconds=0 passes fast_shutdown.
#   test_nodepool_summary              default / spot-pool (spot) / standard-pool with counts.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_spot_candidates.py
#   uv run pytest tests/unit/test_spot_candidates.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for identify_spot_candidates and check_nodepool_types."""
#
# from types import SimpleNamespace
#
# from frugalia.core import k8s_client
# from frugalia.tools.check_nodepool_types import check_nodepool_types
# from frugalia.tools.identify_spot_candidates import fast_shutdown, identify_spot_candidates
# from tests.conftest import make_container, make_deployment, make_node, make_pdb, plain, pvc_volume
#
#
# def fake_namespace(monkeypatch, deployments, pdbs):
#     monkeypatch.setattr(k8s_client, "list_deployments", lambda ns: deployments)
#     monkeypatch.setattr(k8s_client, "list_pdbs", lambda ns: pdbs)
#
#
# def test_web_frontend_is_candidate(monkeypatch, fake_settings):
#     web = make_deployment("web-frontend", replicas=2, grace=20,
#                           containers=[make_container("nginx", "250m", "128Mi")])
#     fake_namespace(monkeypatch, [web], [make_pdb({"app": "web-frontend"})])
#     [result] = plain(identify_spot_candidates)("demo")
#     assert result.candidate is True
#     assert result.failed == []
#     assert result.monthly_saving_usd == 9.77  # 12.37 on-demand - 2.60 spot
#
#
# def test_stateful_single_replica_not_candidate(monkeypatch, fake_settings):
#     db = make_deployment("db", replicas=1, volumes=[pvc_volume("db-data")])
#     fake_namespace(monkeypatch, [db], [])
#     [result] = plain(identify_spot_candidates)("demo")
#     assert result.candidate is False
#     assert "stateless" in result.failed and "replicas_ge_2" in result.failed
#     assert result.monthly_saving_usd == 0.0
#
#
# def test_grace_zero_is_fast():
#     assert fast_shutdown(SimpleNamespace(termination_grace_period_seconds=0))
#     assert not fast_shutdown(SimpleNamespace(termination_grace_period_seconds=None))  # default 30
#
#
# def test_nodepool_summary(monkeypatch, fake_settings):
#     nodes = [
#         make_node("server-0"),
#         make_node("agent-0", {"cloud.google.com/gke-nodepool": "standard-pool"}),
#         make_node("agent-1", {"cloud.google.com/gke-nodepool": "standard-pool"}),
#         make_node("agent-2", {"cloud.google.com/gke-nodepool": "spot-pool", "cloud.google.com/gke-spot": "true"}),
#     ]
#     monkeypatch.setattr(k8s_client, "list_nodes", lambda: nodes)
#     pools = {p.pool: p for p in plain(check_nodepool_types)()}
#     assert pools["default"].nodes == 1 and not pools["default"].spot
#     assert pools["standard-pool"].nodes == 2 and not pools["standard-pool"].spot
#     assert pools["spot-pool"].spot is True
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - A PDB whose selector does not equal the factory's {"app": name} labels -> has_pdb fails.
# - Forgetting fake_settings: pricing then reads the real (maybe still commented) pricing.yaml.
# =====================================================================
