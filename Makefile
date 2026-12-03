# =====================================================================
# FILE:        Makefile
# PURPOSE:     Short, memorable commands for every routine task: setup, lint, test, run the
#              MCP server locally, create/destroy the k3d lab, build/import images, deploy
#              manifests and kagent resources. Each target is a thin wrapper - read the recipe
#              to learn the real command.
# SRS:         NFR-MAINT-1, NFR-FREE-1
# MILESTONE:   M1 (lab targets), M3 (lint/test), M6 (build/import/deploy), M7 (kagent-apply)
# LEARN FIRST: Make basics: targets, recipes (TAB-indented), .PHONY, variables
#              (Study Guide ch. 1 "Tooling")
# DEPENDS ON:  uv, k3d, kubectl, helm, docker; infra/k3d-cluster.sh; scripts/*.sh
# USED BY:     you; START_HERE.md; docs/RUNBOOK.md; COMMANDS.md
# FUNCTIONS:
#   help        WHAT: prints every target with its comment. WHY: self-documenting.
#               HOW: grep lines "target: ## text" and format them. TEST: `make help`.
#   setup       WHAT: uv sync + copy .env.example to .env if missing.
#   lint        WHAT: ruff check + mypy on src/ and webhook/.
#   test        WHAT: unit tests only (no cluster, no LLM).
#   run-local   WHAT: runs the MCP server on localhost:8000 using port-forwarded Prometheus.
#   lab-up / lab-down  WHAT: wrap scripts/lab-up.sh and scripts/lab-down.sh.
#   build       WHAT: builds the three images (mcp, webhook, kagent-cmd).
#   import      WHAT: `k3d image import` so the cluster can use local images without a registry.
#   deploy      WHAT: applies namespaces, RBAC, frugalia-mcp, webhook, demo workloads.
#   kagent-apply WHAT: applies ModelConfigs, RemoteMCPServers, Agents, CronJobs, alerts.
#   port-forward / rbac-check  WHAT: wrap the scripts of the same name.
#   clean       WHAT: removes caches (never the cluster, never .env).
#     EDGE (all): every target fails fast because recipes run with `set -e` semantics per line.
#     TEST (all): run `make help` and then each target once during its milestone.
# HOW TO ACTIVATE:
#   1. uv run python scripts/uncomment_reference.py Makefile
#   2. CHECK that each recipe line starts with a real TAB (the reference writes "# <TAB>").
#   3. make help
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# # # Variables you may override: make build TAG=0.2.0
# CLUSTER ?= frugalia
# TAG ?= 0.1.0
# MCP_IMAGE ?= frugalia-mcp:$(TAG)
# WEBHOOK_IMAGE ?= frugalia-webhook:$(TAG)
# KAGENT_CMD_IMAGE ?= frugalia/kagent-cmd:$(TAG)
#
# .PHONY: help setup lint test run-local lab-up lab-down build import deploy kagent-apply \
#         port-forward rbac-check clean
#
# # # Show every target and its description (the text after "##").
# help: ## Show this help
# 	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "%-14s %s\n", $$1, $$2}'
#
# # # Install Python deps into .venv and create .env from the example once.
# setup: ## uv sync + create .env from .env.example
# 	uv sync
# 	@test -f .env || cp .env.example .env
#
# # # Static checks. mypy only on our packages, not tests.
# lint: ## ruff + mypy
# 	uv run ruff check .
# 	uv run mypy src webhook
#
# # # Unit tests only: no cluster, no LLM, no API keys.
# test: ## Run unit tests
# 	uv run pytest -m "not integration and not eval" -q
#
# # # Run the MCP server on your laptop (needs scripts/port-forward.sh running).
# run-local: ## Run frugalia-mcp on localhost:8000
# 	uv run python -m frugalia.main
#
# # # Create the k3d cluster and install Prometheus, OpenCost, kagent.
# lab-up: ## Create the k3d lab
# 	bash scripts/lab-up.sh
#
# # # Destroy the lab (asks for confirmation inside the script).
# lab-down: ## Delete the k3d lab
# 	bash scripts/lab-down.sh
#
# # # Build all three images locally.
# build: ## Build images
# 	docker build -t $(MCP_IMAGE) .
# 	docker build -t $(WEBHOOK_IMAGE) -f webhook/Dockerfile .
# 	docker build -t $(KAGENT_CMD_IMAGE) kagent-cmd
#
# # # Load local images into the k3d nodes (no registry, no cost).
# import: ## Import images into k3d
# 	k3d image import $(MCP_IMAGE) $(WEBHOOK_IMAGE) $(KAGENT_CMD_IMAGE) -c $(CLUSTER)
#
# # # Apply our own workloads. Secrets are created by hand (see secrets.example.yaml).
# deploy: ## Apply namespaces, RBAC, frugalia-mcp, webhook, demo workloads
# 	kubectl apply -f kubernetes/namespaces.yaml
# 	kubectl apply -f kubernetes/rbac.yaml
# 	kubectl create configmap frugalia-config -n kagent --from-file=config/ --dry-run=client -o yaml | kubectl apply -f -
# 	kubectl apply -f kubernetes/frugalia-mcp.yaml
# 	kubectl apply -f kubernetes/webhook/deployment.yaml
# 	kubectl apply -f kubernetes/demo-workloads/
#
# # # Apply kagent custom resources and automation.
# kagent-apply: ## Apply ModelConfigs, MCP servers, Agents, CronJobs, alert rules
# 	kubectl apply -f kubernetes/model-configs.yaml
# 	kubectl apply -f kubernetes/slack-mcp.yaml
# 	kubectl apply -f kubernetes/remote-mcp-servers.yaml
# 	kubectl apply -f kubernetes/agents/
# 	kubectl apply -f kubernetes/cronjobs/
# 	kubectl apply -f kubernetes/prometheus-alerts/alert-rules.yaml
#
# # # Forward Prometheus, OpenCost, frugalia-mcp and kagent UI to localhost.
# port-forward: ## Start port-forwards
# 	bash scripts/port-forward.sh
#
# # # Verify RBAC: reads allowed, deletes denied (NFR-SEC-1).
# rbac-check: ## Check RBAC with kubectl auth can-i
# 	bash scripts/rbac-check.sh
#
# # # Remove caches only. Never deletes the cluster or .env.
# clean: ## Remove Python caches
# 	find . -name __pycache__ -type d -prune -exec rm -r {} +
# 	rm -rf .pytest_cache .ruff_cache .mypy_cache
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Recipe lines indented with spaces -> "missing separator". They MUST start with a TAB.
# - Writing `$1` in awk inside a recipe: Make eats it. Use `$$1`.
# - Forgetting `make import` after `make build`: pods stay in ErrImageNeverPull/ImagePullBackOff.
# - Running `make deploy` before creating secrets: frugalia-mcp crashes on missing APPROVAL_SECRET.
# =====================================================================
