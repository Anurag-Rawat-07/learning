# =====================================================================
# FILE:        Dockerfile
# PURPOSE:     Builds the frugalia-mcp container image (our Python MCP server). The image
#              installs dependencies with uv, runs as a non-root user and serves MCP over
#              Streamable HTTP on port 8000. It is imported into k3d (no registry needed).
# SRS:         FR-MCP-1, NFR-SEC-3, NFR-FREE-1
# MILESTONE:   M6
# LEARN FIRST: Docker layers and caching, non-root containers, uv in Docker
#              (Study Guide ch. 2 "Containers"; Free Ed. ch. 6 "Deploying frugalia-mcp")
# DEPENDS ON:  pyproject.toml, README.md, src/frugalia/, config/
# USED BY:     Makefile (build, import), kubernetes/frugalia-mcp.yaml (image frugalia-mcp:0.1.0)
# FUNCTIONS:
#   (stage) base image python:3.12-slim
#     WHAT:  small Debian image with Python 3.12.
#     WHY:   slim is ~50 MB vs ~1 GB for the full image; we need no compilers.
#     HOW:   1. FROM python:3.12-slim  2. copy the uv binary from the official uv image.
#     EDGE:  if a dependency ever needs a C compiler, add build-essential in a builder stage.
#     TEST:  `docker build -t frugalia-mcp:0.1.0 .` succeeds (make build).
#   (step) dependency install
#     WHAT:  `uv sync --no-dev` installs only runtime deps into /app/.venv.
#     WHY:   pyproject is copied before src/ so dependency layers are cached between builds.
#     HOW:   1. copy pyproject + README  2. sync deps without the project  3. copy src + config
#            4. sync again to install the project itself.
#     EDGE:  no uv.lock yet -> we do not pass --frozen; add it once uv.lock is committed.
#     TEST:  `docker run --rm frugalia-mcp:0.1.0 python -c "import frugalia"`.
#   (step) runtime user + CMD
#     WHAT:  creates uid 10001, exposes 8000, runs `python -m frugalia.main`.
#     WHY:   runAsNonRoot in the Deployment requires a numeric non-root user.
#     HOW:   useradd, chown /app, USER 10001.
#     EDGE:  the audit log path must be writable -> Deployment mounts an emptyDir at /data.
#     TEST:  pod becomes Ready (tcpSocket probe on 8000).
# HOW TO ACTIVATE:
#   1. Remove the first "# " from every line between the REFERENCE markers
#      (or: uv run python scripts/uncomment_reference.py Dockerfile).
#   2. Delete this header and footer only if you want; Docker ignores comments anyway.
#   3. make build && make import   (builds and loads the image into k3d)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# # syntax=docker/dockerfile:1
# FROM python:3.12-slim
#
# # # Copy the uv binary from its official image (no curl | sh needed).
# COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
#
# # # Make uv put the venv in /app/.venv and never download a different Python.
# ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
#     UV_PYTHON_DOWNLOADS=never \
#     PYTHONUNBUFFERED=1 \
#     PATH="/app/.venv/bin:$PATH"
#
# WORKDIR /app
#
# # # 1) Dependencies only - this layer is cached until pyproject.toml changes.
# COPY pyproject.toml README.md ./
# RUN uv sync --no-dev --no-install-project
#
# # # 2) Our code and config files (pricing.yaml, queries.yaml).
# COPY src ./src
# COPY webhook ./webhook
# COPY config ./config
# RUN uv sync --no-dev
#
# # # 3) Non-root user (numeric uid so Kubernetes runAsNonRoot can verify it).
# RUN useradd --uid 10001 --no-create-home frugalia && chown -R 10001 /app
# USER 10001
#
# EXPOSE 8000
# CMD ["python", "-m", "frugalia.main"]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Copying src/ before running `uv sync --no-install-project`: every code edit then
#   re-downloads all dependencies (slow builds).
# - Forgetting README.md: hatchling reads it (pyproject `readme`) and the build fails.
# - Using `USER frugalia` (a name): runAsNonRoot cannot verify names, use the numeric uid.
# - Pushing to Docker Hub: not needed - `k3d image import` loads local images for free.
# =====================================================================
