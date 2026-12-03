# =====================================================================
# FILE:        webhook/main.py
# PURPOSE:     A tiny FastAPI app that AlertManager calls. For each FIRING alert that has a
#              frugalia_workflow label and was not handled in the last 6 hours, it schedules an
#              agent run in the background and immediately answers 202 Accepted.
# SRS:         FR-AUTO-3, FR-AUTO-4, NFR-REL-2
# MILESTONE:   M8
# LEARN FIRST: FastAPI routes, status codes (202 Accepted), BackgroundTasks, TestClient
#              (Study Guide ch. 3; Free Ed. ch. 8 "Automation")
# DEPENDS ON:  fastapi, webhook.models.AlertmanagerPayload, webhook.agent_invoker
#              (build_task, seen_recently, invoke_agent), frugalia.log
# USED BY:     webhook/Dockerfile (uvicorn webhook.main:app), AlertManager receiver
#              (kubernetes/prometheus-alerts/alertmanager-values.yaml), tests/unit/test_webhook.py
# FUNCTIONS:
#   receive_alerts(payload, background) -> dict   POST /alerts, status 202
#     WHAT:  returns {"started": n} = number of agent runs scheduled.
#     WHY:   AlertManager times out quickly; agent runs take minutes -> run them after replying.
#     HOW:   1 for each alert: skip if status != "firing"  2 skip if seen_recently(fingerprint)
#            3 build_task(labels["frugalia_workflow"], labels, annotations["summary"]) -> skip None
#            4 background.add_task(agent_invoker.invoke_agent, agent, task)  5 count.
#     EDGE:  resolved alerts (send_resolved is false anyway) -> 0; unknown workflow -> 0;
#            missing frugalia_workflow label -> 0.
#     TEST:  test_webhook.py: firing -> 202/started 1; repeat -> 0; resolved -> 0.
#   healthz() -> dict   GET /healthz -> {"ok": True}   (readiness/liveness probe)
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py webhook/main.py webhook/models.py webhook/agent_invoker.py
#   uv run pytest tests/unit/test_webhook.py -q
#   local run: uv run uvicorn webhook.main:app --port 8080
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """FastAPI app: AlertManager webhook -> background agent runs."""
#
# from fastapi import BackgroundTasks, FastAPI
#
# from frugalia.log import get_logger, setup_logging
# from webhook import agent_invoker
# from webhook.models import AlertmanagerPayload
#
# setup_logging()  # this module IS the entry point of the webhook process
# log = get_logger(__name__)
#
# app = FastAPI(title="frugalia-alert-webhook")
#
#
# @app.post("/alerts", status_code=202)
# def receive_alerts(payload: AlertmanagerPayload, background: BackgroundTasks) -> dict:
#     """Schedule one agent run per new firing alert; reply 202 immediately."""
#     started = 0
#     for alert in payload.alerts:
#         if alert.status != "firing":
#             continue
#         # # Call through the module (agent_invoker.x) so tests can monkeypatch it.
#         if agent_invoker.seen_recently(alert.fingerprint):
#             continue
#         workflow = alert.labels.get("frugalia_workflow", "")
#         job = agent_invoker.build_task(workflow, alert.labels, alert.annotations.get("summary", ""))
#         if job is None:
#             log.info(f"ignoring alert without known workflow: {alert.labels.get('alertname')}")
#             continue
#         agent, task = job
#         # # BackgroundTasks run after the response is sent, in a thread (our function is sync).
#         background.add_task(agent_invoker.invoke_agent, agent, task)
#         started += 1
#     return {"started": started}
#
#
# @app.get("/healthz")
# def healthz() -> dict:
#     """Liveness/readiness probe."""
#     return {"ok": True}
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running the agent inside the request: AlertManager times out and re-sends -> duplicate runs.
# - Marking an alert as "seen" before checking its workflow is fine, but do not mark RESOLVED ones.
# - `from webhook.agent_invoker import invoke_agent`: the test's monkeypatch would not apply.
# - Returning 200 vs 202: either works for AlertManager; 202 documents "accepted, not done".
# =====================================================================
