# =====================================================================
# FILE:        scripts/rbac-check.sh
# PURPOSE:     Proves the RBAC promises of NFR-SEC-1 with `kubectl auth can-i`, impersonating
#              the frugalia-mcp ServiceAccount: reads allowed, patch only in demo, NO delete,
#              no secrets. Prints PASS/FAIL per check and exits 1 on any FAIL.
# SRS:         NFR-SEC-1, NFR-SEC-2, FR-RM-2
# MILESTONE:   M6
# LEARN FIRST: `kubectl auth can-i --as=system:serviceaccount:<ns>:<name>` (Study Guide ch. 7)
# DEPENDS ON:  kubernetes/rbac.yaml applied
# USED BY:     Makefile rbac-check, docs/ROADMAP.md M6 "tests that must pass"
# FUNCTIONS:
#   check(expected, args...)   runs can-i, compares "yes"/"no" with expected, counts failures.
#     EDGE:  can-i exits 1 when the answer is "no" -> `|| true` so set -e does not abort.
#     TEST:  this script IS the test; all lines must say PASS.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py scripts/rbac-check.sh
#   make rbac-check
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# set -euo pipefail
#
# SA="system:serviceaccount:kagent:frugalia-mcp"
# failures=0
#
# check() {
#   local expected="$1"
#   shift
#   local actual
#   actual="$(kubectl auth can-i "$@" --as="$SA" 2>/dev/null || true)"
#   if [[ "$actual" == "$expected" ]]; then
#     echo "PASS  can-i $* -> $actual"
#   else
#     echo "FAIL  can-i $* -> $actual (expected $expected)"
#     failures=$((failures + 1))
#   fi
# }
#
# # # --- reads the tools need (expected: yes) ---
# check yes list pods -A
# check yes list deployments.apps -A
# check yes list persistentvolumeclaims -A
# check yes list persistentvolumes
# check yes list nodes
# check yes list services -A
# check yes list endpointslices.discovery.k8s.io -A
# check yes list poddisruptionbudgets.policy -A
#
# # # --- the single write permission (expected: yes only in demo) ---
# check yes patch deployments.apps -n demo
# check no patch deployments.apps -n default
# check no patch deployments.apps -n kube-system
# check no update deployments.apps -n demo
# check no create deployments.apps -n demo
#
# # # --- never delete anything, never read secrets (expected: no) ---
# check no delete deployments.apps -n demo
# check no delete pods -n demo
# check no delete persistentvolumeclaims -n demo
# check no delete persistentvolumes
# check no delete nodes
# check no get secrets -n kagent
# check no list secrets -A
#
# echo
# if [[ "$failures" -gt 0 ]]; then
#   echo "$failures RBAC check(s) FAILED"
#   exit 1
# fi
# echo "All RBAC checks passed."
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running can-i without --as: you test YOUR admin user, which can do everything.
# - Forgetting the API group (deployments.apps): can-i may answer for the wrong resource.
# - `set -e` + can-i "no" (exit 1) without `|| true`: the script stops at the first "no".
# =====================================================================
