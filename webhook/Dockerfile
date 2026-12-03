# =====================================================================
# FILE:        webhook/Dockerfile
# PURPOSE:     Image for the alert webhook (FastAPI on :8080). It also needs the kagent CLI,
#              because invoke_agent() runs `kagent invoke` as a subprocess.
#              Build from the REPO ROOT: docker build -f webhook/Dockerfile .
# SRS:         FR-AUTO-3, NFR-SEC-3
# MILESTONE:   M8
# LEARN FIRST: multi-purpose images, build context vs Dockerfile location
#              (Study Guide ch. 2 "Containers")
# DEPENDS ON:  pyproject.toml, README.md, src/frugalia (logging helpers), webhook/, kagent CLI
# USED BY:     Makefile build/import; kubernetes/webhook/deployment.yaml (frugalia-webhook:0.1.0)
# FUNCTIONS:
#   (image) python:3.12-slim + uv + project deps + kagent CLI
#     WHAT:  runs `uvicorn webhook.main:app --host 0.0.0.0 --port 8080` as uid 10001.
#     WHY:   same base as frugalia-mcp -> shared layers, one thing to learn.
#     HOW:   1 copy uv  2 sync deps  3 copy code  4 install kagent CLI  5 non-root  6 CMD.
#     EDGE:  the kagent CLI install method changes between releases - CHECK kagent docs; the
#            line below uses the documented install script as an example. Pin a version.
#     TEST:  `curl localhost:8080/healthz` via port-forward returns {"ok": true}.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py webhook/Dockerfile
#   docker build -t frugalia-webhook:0.1.0 -f webhook/Dockerfile .   (or make build)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# FROM python:3.12-slim
#
# COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
# ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
#     UV_PYTHON_DOWNLOADS=never \
#     PYTHONUNBUFFERED=1 \
#     PATH="/app/.venv/bin:$PATH"
# WORKDIR /app
#
# # # curl only to fetch the kagent CLI; removed from apt lists to keep the image small.
# RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
#     && rm -rf /var/lib/apt/lists/*
#
# # # kagent CLI - VERIFY the install method and pin a version from the kagent docs.
# # # The script installs the binary into ~/.local/bin or /usr/local/bin depending on version.
# RUN curl -fsSL https://raw.githubusercontent.com/kagent-dev/kagent/main/scripts/get-kagent | bash \
#     && (cp "$HOME/.local/bin/kagent" /usr/local/bin/kagent 2>/dev/null || true) \
#     && kagent version || true
#
# COPY pyproject.toml README.md ./
# RUN uv sync --no-dev --no-install-project
# COPY src ./src
# COPY webhook ./webhook
# RUN uv sync --no-dev
#
# RUN useradd --uid 10001 --no-create-home frugalia && chown -R 10001 /app
# USER 10001
#
# EXPOSE 8080
# CMD ["uvicorn", "webhook.main:app", "--host", "0.0.0.0", "--port", "8080"]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Building from inside webhook/: COPY src fails (outside the build context). Build from root.
# - --host 127.0.0.1: AlertManager cannot reach the pod.
# - Unpinned kagent CLI: a new release may rename `invoke` flags; pin and test.
# - Forgetting KAGENT_URL (env in deployment.yaml): the CLI then targets localhost.
# =====================================================================
