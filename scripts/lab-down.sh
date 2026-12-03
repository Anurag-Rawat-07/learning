# =====================================================================
# FILE:        scripts/lab-down.sh
# PURPOSE:     Deletes the k3d lab cluster after an explicit "yes". This is the ONLY place the
#              cluster is destroyed; coding agents are denied `k3d cluster delete`.
# SRS:         NFR-FREE-1, NFR-MAINT-1
# MILESTONE:   M1
# LEARN FIRST: `read -r`, confirmation prompts in scripts (Study Guide ch. 1 "Tooling")
# DEPENDS ON:  k3d
# USED BY:     Makefile lab-down, docs/RUNBOOK.md
# FUNCTIONS:
#   (script) confirm then `k3d cluster delete frugalia`
#     WHAT:  asks "Type 'yes' to delete cluster frugalia"; anything else aborts.
#     WHY:   all Prometheus history (needed for 7-day percentiles) is lost on delete.
#     EDGE:  cluster missing -> message, exit 0. Tip: `k3d cluster stop frugalia` keeps data.
#     TEST:  k3d cluster list no longer shows frugalia.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py scripts/lab-down.sh
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# set -euo pipefail
#
# CLUSTER="${CLUSTER:-frugalia}"
#
# if ! k3d cluster list "$CLUSTER" >/dev/null 2>&1; then
#   echo "cluster '$CLUSTER' does not exist - nothing to do"
#   exit 0
# fi
#
# echo "This deletes cluster '$CLUSTER' and ALL its data (7 days of Prometheus history)."
# echo "To pause instead, run: k3d cluster stop $CLUSTER"
# read -r -p "Type 'yes' to delete: " answer
# if [[ "$answer" != "yes" ]]; then
#   echo "aborted"
#   exit 1
# fi
#
# k3d cluster delete "$CLUSTER"
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Deleting to "save battery": `k3d cluster stop` keeps history; delete restarts the 3-day wait.
# - Adding a --force flag that skips the prompt "for scripts": keep the human in the loop.
# =====================================================================
