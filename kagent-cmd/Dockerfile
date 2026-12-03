# =====================================================================
# FILE:        kagent-cmd/Dockerfile
# PURPOSE:     Small image that only contains the kagent CLI. The CronJobs run it as
#              `kagent invoke --agent <name> --task <text>` to start nightly audits.
# SRS:         FR-AUTO-1, FR-AUTO-2, NFR-FREE-1
# MILESTONE:   M8
# LEARN FIRST: minimal images, ENTRYPOINT vs CMD/args (Study Guide ch. 2 "Containers")
# DEPENDS ON:  kagent CLI release
# USED BY:     kubernetes/cronjobs/*.yaml (image frugalia/kagent-cmd:0.1.0), Makefile build/import
# FUNCTIONS:
#   (image) debian:bookworm-slim + kagent CLI, ENTRYPOINT ["kagent"]
#     WHAT:  CronJob `args` become CLI arguments: invoke --agent ... --task ...
#     WHY:   no Python needed - smallest possible image, fewer CVEs.
#     HOW:   1 install curl  2 install the CLI  3 non-root  4 ENTRYPOINT.
#     EDGE:  GET THE INSTALL METHOD FROM THE KAGENT DOCS (script, release tarball, or brew) and
#            pin a version. The CLI must reach the kagent controller: set KAGENT_URL in the
#            CronJob (see kubernetes/cronjobs/*.yaml) - check the env var name in the docs.
#     TEST:  docker run --rm frugalia/kagent-cmd:0.1.0 version
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py kagent-cmd/Dockerfile
#   docker build -t frugalia/kagent-cmd:0.1.0 kagent-cmd   (or make build)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# FROM debian:bookworm-slim
#
# RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
#     && rm -rf /var/lib/apt/lists/*
#
# # # VERIFY against the kagent docs and pin a version (e.g. a specific release URL).
# RUN curl -fsSL https://raw.githubusercontent.com/kagent-dev/kagent/main/scripts/get-kagent | bash \
#     && (cp "$HOME/.local/bin/kagent" /usr/local/bin/kagent 2>/dev/null || true)
#
# RUN useradd --uid 10001 --no-create-home kagent
# USER 10001
#
# ENTRYPOINT ["kagent"]
# CMD ["--help"]
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Using `command:` instead of `args:` in the CronJob: overrides ENTRYPOINT and loses "kagent".
# - Installing the CLI as root into $HOME/.local/bin and then running as uid 10001: not on PATH.
# - Pulling `:latest` of the install script forever - pin a release for reproducible builds.
# =====================================================================
