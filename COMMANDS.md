# COMMANDS - every command to set up, start, use and stop Frugalia

Commands are grouped in the order you will need them. Each block says **when it works**:

- ✅ **works now** (scaffold state)
- 🔒 **after activation** of the files named next to it (milestone in brackets)

Run everything from the repository root (`frugalia/`). Never run lab commands unless
`kubectl config current-context` prints `k3d-frugalia`.

---

## 0. One-time tool installation (your laptop)

```bash
# uv (Python package/venv manager; installs Python 3.12 for you)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Docker: install Docker Engine (Linux) or Docker Desktop (macOS/Windows), then:
docker run --rm hello-world               # check Docker works without sudo

# k3d, kubectl, helm (check each project's docs for your OS)
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
# kubectl: https://kubernetes.io/docs/tasks/tools/
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Optional: Ollama for the local model (listen on all interfaces so k3d can reach it)
OLLAMA_HOST=0.0.0.0 ollama serve          # in its own terminal
ollama pull qwen2.5:7b

# Verify
uv --version && docker --version && k3d version && kubectl version --client && helm version
```

## 1. Python project setup ✅ works now

```bash
uv sync                                         # create .venv, install deps from pyproject.toml
cp .env.example .env                            # then edit .env (never commit it)
uv run python -c "import frugalia, webhook"     # packages import
uv run python scripts/check_reference_blocks.py # every code file has a REFERENCE block
uv run ruff check .                             # lint
```

## 2. Activating a file ✅ works now

```bash
# Preferred: type the code yourself, reading the header and docs/IMPLEMENTATION_GUIDE.md.
# Fallback: remove one "# " from every line inside the REFERENCE block (keeps a .bak copy):
uv run python scripts/uncomment_reference.py src/frugalia/core/pricing.py
uv run python scripts/uncomment_reference.py src/frugalia/config.py tests/unit/test_config.py
uv run python scripts/uncomment_reference.py <file> --no-backup     # without .bak
```

## 3. Tests and lint 🔒 after activating the files under test (M3+)

```bash
uv run pytest tests/unit/test_pricing.py -q     # one test file
uv run pytest tests/unit -q                     # all unit tests
uv run pytest -m "not integration and not eval" -q
uv run mypy src webhook                         # type check
make test                                       # 🔒 Makefile activated: unit tests
make lint                                       # 🔒 Makefile activated: ruff + mypy
make help                                       # 🔒 list all make targets
```

## 4. Create the lab cluster 🔒 infra/k3d-cluster.sh, scripts/lab-up.sh, helm values (M1-M2)

```bash
make lab-up                                     # = bash scripts/lab-up.sh
SKIP_KAGENT=1 make lab-up                       # M1-M6: skip kagent to save memory

# What lab-up does, step by step (if you want to run it by hand):
bash infra/k3d-cluster.sh                       # k3d cluster create frugalia (1 server, 3 agents)
kubectl config current-context                  # must print k3d-frugalia
kubectl get nodes -L cloud.google.com/gke-nodepool -L cloud.google.com/gke-spot
kubectl apply -f kubernetes/namespaces.yaml
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add opencost https://opencost.github.io/opencost-helm-chart
helm repo update
helm upgrade --install prometheus prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace -f infra/helm-values/kube-prometheus-stack.yaml --wait
helm show values opencost/opencost | less       # verify keys before installing OpenCost
helm upgrade --install opencost opencost/opencost \
  -n opencost --create-namespace -f infra/helm-values/opencost.yaml --wait
kubectl apply -f kubernetes/demo-workloads/
kubectl get pods -A
```

## 5. Port-forwards 🔒 scripts/port-forward.sh (M1+)

```bash
make port-forward                               # keep this terminal open; Ctrl+C stops all
# Prometheus  http://localhost:9090      OpenCost API http://localhost:9003
# OpenCost UI http://localhost:9091      OpenCost MCP :8081
# frugalia-mcp http://localhost:8000/mcp kagent UI   http://localhost:8082

# Quick checks
curl -s localhost:9090/-/ready
curl -s "localhost:9003/allocation/compute?window=1d&aggregate=namespace" | head -c 400
```

## 6. Run the MCP server locally 🔒 config, log, models, core/*, tools/*, main (M4)

```bash
make run-local                                  # = uv run python -m frugalia.main  (:8000/mcp)
npx @modelcontextprotocol/inspector             # optional: browse/call tools in a browser UI
```

## 7. Secrets 🔒 before M6/M7/M8 (never commit real values)

```bash
read -rs GEMINI_API_KEY; export GEMINI_API_KEY  # type the key, nothing is echoed
kubectl create secret generic kagent-gemini -n kagent --from-literal=GOOGLE_API_KEY="$GEMINI_API_KEY"
read -rs GROQ_API_KEY; export GROQ_API_KEY
kubectl create secret generic kagent-groq -n kagent --from-literal=GROQ_API_KEY="$GROQ_API_KEY"
kubectl create secret generic frugalia-secrets -n kagent \
  --from-literal=approval-secret="$(openssl rand -hex 32)"
read -rs SLACK_MCP_XOXP_TOKEN; export SLACK_MCP_XOXP_TOKEN
kubectl create secret generic slack-mcp-credentials -n kagent \
  --from-literal=SLACK_MCP_XOXP_TOKEN="$SLACK_MCP_XOXP_TOKEN" \
  --from-literal=SLACK_CHANNEL_ID="<CHANNEL_ID>"
kubectl get secrets -n kagent                   # names only; values are never printed
```

## 8. Build, import and deploy frugalia-mcp 🔒 Dockerfile, rbac, frugalia-mcp.yaml (M6)

```bash
make build                                      # docker build the 3 images
make import                                     # k3d image import (no registry needed)
make deploy                                     # namespaces, RBAC, configmap, frugalia-mcp, webhook, demo
kubectl -n kagent rollout status deploy/frugalia-mcp
kubectl -n kagent logs deploy/frugalia-mcp
make rbac-check                                 # all lines must say PASS
```

## 9. kagent, models and agents 🔒 model-configs, remote-mcp-servers, agents (M7)

```bash
make kagent-apply                               # ModelConfigs, Slack MCP, RemoteMCPServers, Agents, CronJobs, alerts
kubectl get modelconfigs,remotemcpservers,agents -n kagent
kubectl explain modelconfig.spec                # if a field is rejected
kagent invoke --help                            # verify CLI flags for your version
kagent invoke --agent frugalia-rightsizing --task "Rightsizing report for namespace demo"
bash scripts/compare-models.sh                  # 3 runs, appends to docs/MODEL_COMPARISON.md
```

## 10. Automation: CronJobs, alerts, webhook 🔒 (M8)

```bash
kubectl get cronjobs -n kagent
kubectl create job -n kagent --from=cronjob/frugalia-rightsizing-audit manual-rs-1   # run now
kubectl logs -n kagent job/manual-rs-1
helm upgrade prometheus prometheus-community/kube-prometheus-stack -n monitoring \
  -f infra/helm-values/kube-prometheus-stack.yaml \
  -f kubernetes/prometheus-alerts/alertmanager-values.yaml
kubectl -n kagent port-forward svc/alert-webhook 8080:8080 &
curl -s localhost:8080/healthz
uv run uvicorn webhook.main:app --port 8080     # run the webhook locally instead
```

## 11. Integration tests and evals 🔒 (M5, M7)

```bash
K3D=1 uv run pytest -m integration -q           # needs lab + port-forward
EVALS=1 uv run pytest -m eval -q                # real LLM calls - uses free-tier quota!
```

## 12. Daily start / stop

```bash
# Start of a session
k3d cluster start frugalia                      # if it was stopped
kubectl config current-context                  # k3d-frugalia
make port-forward                               # second terminal
uv sync

# End of a session (keeps all data, frees CPU/RAM)
k3d cluster stop frugalia

# Destroy the lab completely (asks for "yes"; loses Prometheus history)
make lab-down
```

## 13. CI (M9)

```bash
mkdir -p .github/workflows
uv run python scripts/uncomment_reference.py github-workflows-reference/*.yaml
mv github-workflows-reference/*.yaml .github/workflows/
# then review, commit and push by hand
```

## 14. Housekeeping

```bash
make clean                                      # remove Python caches (never the cluster or .env)
uv run python scripts/check_reference_blocks.py # still 0 missing after activations
```
