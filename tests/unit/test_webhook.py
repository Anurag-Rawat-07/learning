# =====================================================================
# FILE:        tests/unit/test_webhook.py
# PURPOSE:     Tests the alert webhook with FastAPI's TestClient: a firing alert starts one
#              agent run (202, started 1); the same fingerprint again starts none; resolved
#              alerts and unknown workflows start none. invoke_agent is replaced, so no kagent
#              CLI and no LLM are touched.
# SRS:         FR-AUTO-3, FR-AUTO-4
# MILESTONE:   M8
# LEARN FIRST: FastAPI TestClient (BackgroundTasks run right after the response in tests)
#              (Study Guide ch. 3 "Testing")
# DEPENDS ON:  webhook/main.py, webhook/agent_invoker.py, webhook/models.py
# USED BY:     make test / CI
# FUNCTIONS:
#   calls (fixture)           fresh dedupe dict, invoke_agent replaced by a recorder list.
#   client (fixture)          TestClient(main.app); depends on `calls`.
#   alert(...) helper         builds one AlertManager payload.
#   test_firing_starts_agent / test_same_fingerprint_dedupes / test_resolved_ignored /
#   test_unknown_workflow_ignored / test_healthz
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_webhook.py
#   uv run pytest tests/unit/test_webhook.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the AlertManager webhook."""
#
# import pytest
# from fastapi.testclient import TestClient
#
# from webhook import agent_invoker, main
#
#
# @pytest.fixture
# def calls(monkeypatch) -> list[tuple[str, str]]:
#     """Replace invoke_agent with a recorder and reset the dedupe state."""
#     recorded: list[tuple[str, str]] = []
#     monkeypatch.setattr(agent_invoker, "_seen", {})  # fresh dedupe state per test
#     monkeypatch.setattr(agent_invoker, "invoke_agent", lambda agent, task: recorded.append((agent, task)))
#     return recorded
#
#
# @pytest.fixture
# def client(calls) -> TestClient:
#     """TestClient for the webhook app (depends on `calls` so invoke_agent is always faked)."""
#     return TestClient(main.app)
#
#
# def alert(status="firing", workflow="rightsizing", fingerprint="abc123") -> dict:
#     return {
#         "status": status,
#         "alerts": [{
#             "status": status,
#             "labels": {"alertname": "NamespaceCPUOverProvisioned", "namespace": "demo",
#                        "frugalia_workflow": workflow},
#             "annotations": {"summary": "Namespace demo uses less than 20% of its requested CPU."},
#             "fingerprint": fingerprint,
#         }],
#     }
#
#
# def test_firing_starts_agent(client, calls):
#     response = client.post("/alerts", json=alert())
#     assert response.status_code == 202
#     assert response.json() == {"started": 1}
#     assert calls[0][0] == "frugalia-rightsizing"
#     assert "demo" in calls[0][1]
#
#
# def test_same_fingerprint_dedupes(client):
#     client.post("/alerts", json=alert())
#     assert client.post("/alerts", json=alert()).json() == {"started": 0}
#
#
# def test_resolved_ignored(client):
#     assert client.post("/alerts", json=alert(status="resolved")).json() == {"started": 0}
#
#
# def test_unknown_workflow_ignored(client):
#     assert client.post("/alerts", json=alert(workflow="something-else")).json() == {"started": 0}
#
#
# def test_healthz(client):
#     assert client.get("/healthz").json() == {"ok": True}
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Not resetting agent_invoker._seen: test order changes results (state leaks between tests).
# - Letting the real invoke_agent run: it would try to start the kagent CLI.
# =====================================================================
