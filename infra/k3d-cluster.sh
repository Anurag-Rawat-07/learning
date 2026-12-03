# =====================================================================
# FILE:        infra/k3d-cluster.sh
# PURPOSE:     Creates the free local lab cluster "frugalia": k3s in Docker with 1 server and
#              3 agents. Agents 0-1 imitate a GKE "standard-pool"; agent 2 imitates a
#              "spot-pool" (labels + NoSchedule taint), so spot logic can be tested for free.
# SRS:         FR-LAB-1, NFR-FREE-1
# MILESTONE:   M1
# LEARN FIRST: k3d node filters (@server:0, @agent:2), node labels vs taints, why Traefik is
#              disabled (Free Ed. ch. 2 "The k3d lab")
# DEPENDS ON:  docker, k3d v5+
# USED BY:     scripts/lab-up.sh
# FUNCTIONS:
#   (script) k3d cluster create frugalia ...
#     WHAT:  one command with labels and a taint per node group.
#     WHY:   the GKE label names make our code cloud-realistic: the same label checks work on GKE.
#     HOW:   1 refuse if the cluster exists  2 k3d cluster create with --k3s-arg node labels
#            and taint  3 --wait until nodes are ready.
#     EDGE:  `--k3s-node-label` is deprecated in k3d v5; we use --k3s-arg "--node-label=...".
#            Traefik disabled so LoadBalancer demos can use any port without clashes.
#     TEST:  kubectl get nodes -L cloud.google.com/gke-nodepool,cloud.google.com/gke-spot
#            and kubectl describe node k3d-frugalia-agent-2 | grep Taints
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py infra/k3d-cluster.sh
#   bash infra/k3d-cluster.sh    (normally called by scripts/lab-up.sh)
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# # # Create the k3d lab cluster. Safe to re-run: exits early if it already exists.
# set -euo pipefail
#
# CLUSTER="${CLUSTER:-frugalia}"
#
# if k3d cluster list "$CLUSTER" >/dev/null 2>&1; then
#   echo "cluster '$CLUSTER' already exists - nothing to do"
#   exit 0
# fi
#
# k3d cluster create "$CLUSTER" \
#   --servers 1 \
#   --agents 3 \
#   --k3s-arg "--disable=traefik@server:0" \
#   --k3s-arg "--node-label=cloud.google.com/gke-nodepool=standard-pool@agent:0,1" \
#   --k3s-arg "--node-label=cloud.google.com/gke-nodepool=spot-pool@agent:2" \
#   --k3s-arg "--node-label=cloud.google.com/gke-spot=true@agent:2" \
#   --k3s-arg "--node-taint=cloud.google.com/gke-spot=true:NoSchedule@agent:2" \
#   --wait
#
# # # k3d switches kubectl to the new context "k3d-frugalia" automatically.
# kubectl config use-context "k3d-$CLUSTER"
# kubectl get nodes -L cloud.google.com/gke-nodepool -L cloud.google.com/gke-spot
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Forgetting the taint: every pod lands on the "spot" node and the spot demo is meaningless.
# - Labels on @server:0 by mistake: the control-plane node becomes part of a pool.
# - Running with too little Docker memory (< 6 GB): Prometheus + kagent get OOMKilled.
# =====================================================================
