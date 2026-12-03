# =====================================================================
# FILE:        scripts/port-forward.sh
# PURPOSE:     Starts every port-forward you need for local development in one terminal and
#              stops them all on Ctrl+C: Prometheus :9090, OpenCost API :9003, OpenCost UI
#              :9091, OpenCost MCP :8081, frugalia-mcp :8000 and the kagent UI :8082.
# SRS:         NFR-MAINT-1
# MILESTONE:   M1 (Prometheus), M2 (OpenCost), M6 (frugalia-mcp), M7 (kagent UI)
# LEARN FIRST: kubectl port-forward, background jobs and `trap` in bash (Study Guide ch. 1)
# DEPENDS ON:  the lab (scripts/lab-up.sh), kubectl context k3d-frugalia
# USED BY:     Makefile port-forward, `make run-local` (needs Prometheus on :9090)
# FUNCTIONS:
#   forward(ns, target, ports...)   start one `kubectl port-forward` in the background.
#     EDGE:  a missing service (e.g. frugalia-mcp before M6) only prints an error for that line;
#            the others keep running. kagent UI service name/port: VERIFY with
#            `kubectl get svc -n kagent`.
#   trap 'kill 0' EXIT              Ctrl+C stops every forward started by this script.
#     TEST:  curl -s localhost:9090/-/ready ; curl -s localhost:9003/healthz
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py scripts/port-forward.sh
#   make port-forward   (leave this terminal open)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# set -euo pipefail
#
# if [[ "$(kubectl config current-context)" != "k3d-frugalia" ]]; then
#   echo "kube context is not k3d-frugalia - aborting"
#   exit 1
# fi
#
# # # Kill all background port-forwards when this script exits (Ctrl+C).
# trap 'kill 0' EXIT
#
# forward() {
#   local ns="$1" target="$2"
#   shift 2
#   echo "forwarding $ns/$target -> $*"
#   kubectl -n "$ns" port-forward "$target" "$@" >/dev/null &
# }
#
# forward monitoring svc/prometheus-kube-prometheus-prometheus 9090:9090
# # # OpenCost: API 9003, UI 9090 (mapped to 9091 locally to avoid clashing with Prometheus), MCP 8081.
# forward opencost svc/opencost 9003:9003 9091:9090 8081:8081
# forward kagent svc/frugalia-mcp 8000:8000
# forward kagent svc/kagent-ui 8082:8080
#
# echo "Prometheus http://localhost:9090 | OpenCost API :9003 UI http://localhost:9091 MCP :8081"
# echo "frugalia-mcp http://localhost:8000/mcp | kagent UI http://localhost:8082"
# echo "Press Ctrl+C to stop all port-forwards."
# wait
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Forwarding frugalia-mcp to :8000 AND running `make run-local` (also :8000) -> port in use.
# - Closing the terminal: forwards stop and tools fail with "connection refused".
# - Port-forwards drop when a pod restarts; just re-run the script.
# =====================================================================
