# =====================================================================
# FILE:        scripts/lab-up.sh
# PURPOSE:     One command to build the whole free lab: k3d cluster, kube-prometheus-stack,
#              OpenCost, kagent, our namespaces and the demo workloads. Idempotent: re-running
#              upgrades what exists.
# SRS:         FR-LAB-1, FR-LAB-2, NFR-FREE-1, NFR-MAINT-1
# MILESTONE:   M1 (cluster + Prometheus + demo), M2 (OpenCost), M7 (kagent)
# LEARN FIRST: helm upgrade --install, helm repos vs OCI charts, kubectl rollout status
#              (Free Ed. ch. 2 "The k3d lab")
# DEPENDS ON:  infra/k3d-cluster.sh, infra/helm-values/*.yaml,
#              kubernetes/prometheus-alerts/alertmanager-values.yaml, kubernetes/namespaces.yaml,
#              kubernetes/demo-workloads/
# USED BY:     Makefile lab-up, START_HERE.md, docs/RUNBOOK.md
# FUNCTIONS:
#   require(cmd)          exit with a message if a CLI is missing.
#   guard_context()       refuse to continue unless kubectl's context is k3d-frugalia.
#   install_monitoring()  helm upgrade --install prometheus (+ AlertManager values).
#   install_opencost()    helm upgrade --install opencost.
#   install_kagent()      kagent CRDs + kagent chart (OCI). VERIFY chart URLs/values in kagent docs.
#   main                  run everything in order, then print next steps.
#     EDGE:  SKIP_KAGENT=1 skips kagent (useful at M1-M6 to save laptop memory).
#     TEST:  kubectl get pods -A shows everything Running; make port-forward works.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py scripts/lab-up.sh
#   make lab-up
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# set -euo pipefail
#
# CLUSTER="${CLUSTER:-frugalia}"
# CONTEXT="k3d-$CLUSTER"
# ROOT="$(cd "$(dirname "$0")/.." && pwd)"
#
# require() {
#   command -v "$1" >/dev/null 2>&1 || { echo "missing required tool: $1"; exit 1; }
# }
#
# guard_context() {
#   # # NEVER touch any other cluster (a work cluster in your kubeconfig, for example).
#   local current
#   current="$(kubectl config current-context)"
#   if [[ "$current" != "$CONTEXT" ]]; then
#     echo "current kube context is '$current', expected '$CONTEXT' - aborting"
#     exit 1
#   fi
# }
#
# install_monitoring() {
#   helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
#   helm repo update >/dev/null
#   local values=(-f "$ROOT/infra/helm-values/kube-prometheus-stack.yaml")
#   # # Add AlertManager routing only once the file has been activated (M8).
#   if grep -q '^alertmanager:' "$ROOT/kubernetes/prometheus-alerts/alertmanager-values.yaml"; then
#     values+=(-f "$ROOT/kubernetes/prometheus-alerts/alertmanager-values.yaml")
#   fi
#   helm upgrade --install prometheus prometheus-community/kube-prometheus-stack \
#     -n monitoring --create-namespace "${values[@]}" --wait --timeout 10m
# }
#
# install_opencost() {
#   helm repo add opencost https://opencost.github.io/opencost-helm-chart >/dev/null
#   helm repo update >/dev/null
#   helm upgrade --install opencost opencost/opencost \
#     -n opencost --create-namespace -f "$ROOT/infra/helm-values/opencost.yaml" --wait --timeout 10m
# }
#
# install_kagent() {
#   # # VERIFY these chart locations and the provider values in the kagent docs.
#   helm upgrade --install kagent-crds oci://ghcr.io/kagent-dev/kagent/helm/kagent-crds \
#     -n kagent --create-namespace --wait
#   helm upgrade --install kagent oci://ghcr.io/kagent-dev/kagent/helm/kagent \
#     -n kagent --set providers.default=gemini --wait --timeout 10m
# }
#
# main() {
#   for tool in docker k3d kubectl helm; do require "$tool"; done
#   bash "$ROOT/infra/k3d-cluster.sh"
#   guard_context
#   kubectl apply -f "$ROOT/kubernetes/namespaces.yaml"
#   install_monitoring
#   install_opencost
#   if [[ "${SKIP_KAGENT:-0}" != "1" ]]; then install_kagent; fi
#   kubectl apply -f "$ROOT/kubernetes/demo-workloads/"
#   echo
#   echo "Lab is up. Next: make port-forward   (Prometheus :9090, OpenCost :9003)"
#   echo "Then create secrets: see kubernetes/secrets.example.yaml"
# }
#
# main "$@"
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running it while kubectl points at another cluster: guard_context exists for this.
# - `helm install` instead of `upgrade --install`: the second run fails with "already exists".
# - Installing kagent without a Secret for the default provider: its pods may crash-loop until
#   kagent-gemini exists (create secrets right after the namespaces).
# =====================================================================
