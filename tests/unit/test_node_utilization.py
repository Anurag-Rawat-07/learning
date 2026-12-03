# =====================================================================
# FILE:        tests/unit/test_node_utilization.py
# PURPOSE:     Tests check_node_utilization: a node at 20% requested CPU is underused, a node
#              at 80% is not; rows are sorted emptiest first; missing memory data -> 0.0.
# SRS:         FR-BP-1, FR-BP-3
# MILESTONE:   M5
# LEARN FIRST: see test_rightsizing.py
# DEPENDS ON:  src/frugalia/tools/check_node_utilization.py, prometheus_client.run_named (faked)
# USED BY:     make test / CI
# FUNCTIONS:
#   test_underused_node      node-a (0.2) underused, node-b (0.8) not, node-a first.
#   test_no_nodes            empty Prometheus result -> [].
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_node_utilization.py
#   uv run pytest tests/unit/test_node_utilization.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the check_node_utilization tool."""
#
# from frugalia.core import prometheus_client
# from frugalia.core.models import Sample
# from frugalia.tools.check_node_utilization import check_node_utilization
# from tests.conftest import plain
#
#
# def node_samples(values: dict[str, float]) -> list[Sample]:
#     return [Sample(labels={"node": node}, value=value) for node, value in values.items()]
#
#
# def test_underused_node(monkeypatch, fake_settings):
#     data = {
#         "node_cpu_requested_ratio": node_samples({"node-b": 0.8, "node-a": 0.2}),
#         "node_mem_requested_ratio": node_samples({"node-a": 0.3}),
#     }
#     monkeypatch.setattr(prometheus_client, "run_named", lambda name, ns="", days=7: data[name])
#     rows = plain(check_node_utilization)(0.4)
#     assert [r.node for r in rows] == ["node-a", "node-b"]
#     assert rows[0].underused is True
#     assert rows[1].underused is False
#     assert rows[1].mem_requested_ratio == 0.0  # missing -> 0
#
#
# def test_no_nodes(monkeypatch, fake_settings):
#     monkeypatch.setattr(prometheus_client, "run_named", lambda name, ns="", days=7: [])
#     assert plain(check_node_utilization)(0.4) == []
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Calling the tool without an explicit threshold through plain(): the Field default works
#   only via FastMCP validation in some versions - pass 0.4 explicitly in tests.
# =====================================================================
