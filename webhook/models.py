# =====================================================================
# FILE:        webhook/models.py
# PURPOSE:     Pydantic models for the JSON body AlertManager POSTs to a webhook receiver.
#              Only the fields we use are modelled; pydantic ignores the rest (receiver,
#              groupLabels, externalURL, startsAt, ...).
# SRS:         FR-AUTO-3
# MILESTONE:   M8
# LEARN FIRST: AlertManager webhook payload format (version 4), alert fingerprints
#              (Study Guide ch. 4 "Prometheus & alerting"; Free Ed. ch. 8 "Automation")
# DEPENDS ON:  pydantic
# USED BY:     webhook/main.py (request body type), tests/unit/test_webhook.py
# FUNCTIONS:
#   Alert(status, labels, annotations={}, fingerprint)
#     WHAT:  one alert: "firing"/"resolved", labels (incl. alertname, namespace,
#            frugalia_workflow), annotations (summary), fingerprint (stable id per label set).
#     EDGE:  annotations may be missing -> {}.
#     TEST:  test_webhook.py posts a minimal payload.
#   AlertmanagerPayload(status, alerts: list[Alert])
#     WHAT:  the whole POST body (a group of alerts).
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py webhook/models.py
#   uv run pytest tests/unit/test_webhook.py -q   (after main.py and agent_invoker.py)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """AlertManager webhook payload models (only the fields we use)."""
#
# from pydantic import BaseModel
#
#
# class Alert(BaseModel):
#     """One alert inside an AlertManager notification."""
#
#     status: str  # "firing" or "resolved"
#     labels: dict[str, str]
#     annotations: dict[str, str] = {}
#     fingerprint: str  # hash of the label set; identical for repeats of the same alert
#
#
# class AlertmanagerPayload(BaseModel):
#     """The JSON body AlertManager POSTs (version "4" format)."""
#
#     status: str
#     alerts: list[Alert]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Modelling every AlertManager field with required types: one version change breaks parsing.
# - Assuming one alert per POST: AlertManager groups alerts; always loop.
# - Using `startsAt` as a dedupe key instead of `fingerprint`.
# =====================================================================
