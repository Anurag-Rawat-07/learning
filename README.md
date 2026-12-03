# Frugalia (Free Edition)

> **Status: Reference scaffold. Nothing is implemented yet. See [START_HERE.md](START_HERE.md).**
> Every code and config file contains its full implementation as **commented-out reference
> code** with explanations. You activate files one by one while you learn (milestones M1-M10 in
> [docs/ROADMAP.md](docs/ROADMAP.md)).

## Overview

Frugalia is a Kubernetes-native **AI FinOps assistant** that runs entirely for free on a laptop.
It finds wasted cloud spend (over-provisioned requests, unused disks and load balancers,
workloads that could run on spot nodes, half-empty nodes), estimates the monthly savings, and
reports them through AI agents to Slack. It can also apply one rightsizing change at a time,
but only after a dry run and explicit human approval.

**Design principle:** deterministic Python code computes every number; the LLM only orchestrates
and explains. Every tool result stays small (max 50 rows, ~1,000 tokens typical). Only one tool
writes, with a two-phase dry-run + approval-token flow. RBAC has no `delete` verb anywhere.

## Free-first stack

| Layer | Tool | Cost |
|---|---|---|
| Cluster | k3d (k3s in Docker): 1 server + 3 agents, agent-2 is a fake spot pool | free |
| Metrics | kube-prometheus-stack (release `prometheus`, ns `monitoring`) | free |
| Cost data | OpenCost with custom pricing + built-in MCP server (ns `opencost`) | free |
| Agents | kagent (`kagent.dev/v1alpha2`, ns `kagent`) | free |
| LLMs | Gemini free tier, Groq free tier, Ollama local | free tiers / local |
| Our MCP server | `frugalia-mcp` (FastMCP, Streamable HTTP `:8000/mcp`, 9 tools) | free |
| Alerts → agents | `alert-webhook` (FastAPI `:8080`) | free |
| Notifications | open-source Slack MCP server + free Slack workspace | free |
| CI | GitHub Actions (public repo) | free |

## Architecture

```
                         ┌──────────────────────── k3d cluster "frugalia" ───────────────────────────┐
                         │                                                                            │
  CronJobs (20-23h IST) ─┼─► kagent-cmd ─┐                                                            │
                         │               │  kagent invoke                                             │
  Prometheus ─► Alert-   │               ▼                                                            │
  rules ─► AlertManager ─┼─► alert-webhook ──► kagent ──► Agents (1 per workflow)                     │
                         │                     │  ModelConfigs: gemini-free | groq-free | ollama-local│
                         │                     │                                                      │
                         │       ┌─────────────┼───────────────────┬────────────────────┐             │
                         │       ▼ MCP          ▼ MCP               ▼ MCP                │             │
                         │  frugalia-mcp    opencost-mcp        slack-mcp ──► Slack      │             │
                         │  (9 tools)       (:8081)             (free workspace)         │             │
                         │   │   │                                                      │             │
                         │   │   └─► Prometheus (metrics: usage p95/p99, OOM, throttling)│             │
                         │   └─────► Kubernetes API (read: cluster-wide; patch: ns demo only)          │
                         │                                                                            │
                         │  nodes: server-0 │ agent-0,1 = standard-pool │ agent-2 = spot-pool (taint) │
                         │  ns demo: checkout, report-worker, web-frontend, orphan PVC, idle LB, ...  │
                         └────────────────────────────────────────────────────────────────────────────┘
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Status

Reference scaffold - nothing implemented yet; see [START_HERE.md](START_HERE.md) and
[docs/PROGRESS.md](docs/PROGRESS.md).

## Prerequisites

- Linux/macOS/WSL2 with 8+ GB RAM free for Docker (16 GB machine recommended)
- Docker, [k3d](https://k3d.io) v5+, kubectl, Helm 3
- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for you)
- Free accounts: Google AI Studio (Gemini key, **no billing**), Groq, a free Slack workspace
- Optional: [Ollama](https://ollama.com) with a tool-calling model (e.g. `qwen2.5:7b`)

## Quickstart (after activation)

See [COMMANDS.md](COMMANDS.md) for every command with explanations.

```bash
make setup            # uv sync + .env
make lab-up           # k3d + Prometheus + OpenCost + kagent + demo workloads
make port-forward     # in a second terminal
# create secrets: see kubernetes/secrets.example.yaml
make build import deploy kagent-apply
make rbac-check
```

## Commands

Today (scaffold), only these work:

```bash
uv sync                                          # create .venv and install dependencies
uv run python -c "import frugalia, webhook"      # packages import (docstrings only)
uv run python scripts/check_reference_blocks.py  # every code file has a REFERENCE block
uv run ruff check .                              # lint the live helper scripts
uv run python scripts/uncomment_reference.py <file>   # activate one file (fallback to typing)
```

Everything else is listed in [COMMANDS.md](COMMANDS.md) and becomes available as you activate
the matching files.

## Configuration

`frugalia-mcp` reads environment variables (or `.env`, see `.env.example`). Field names in
`src/frugalia/config.py` are the variable names in lower case.

| Variable | Default | Meaning |
|---|---|---|
| `PROMETHEUS_URL` | `http://localhost:9090` | Prometheus HTTP API |
| `OPENCOST_URL` | `http://localhost:9003` | OpenCost API (optional cross-check) |
| `APPROVAL_SECRET` | `change-me` | HMAC secret for approval tokens (set a real one!) |
| `PROTECTED_NAMESPACES` | `kube-system,monitoring,kagent,opencost` | never analysed or patched |
| `PRICING_FILE` | `config/pricing.yaml` | unit prices (must match OpenCost) |
| `QUERIES_FILE` | `config/queries.yaml` | named PromQL templates |
| `AUDIT_LOG_PATH` | `audit.jsonl` | JSON-lines log of applied patches |
| `CPU_HEADROOM` / `MEM_HEADROOM` | `1.2` / `1.3` | multiplier on p95 CPU / p99 memory |
| `MIN_CPU_CORES` / `MIN_MEM_BYTES` | `0.05` / `67108864` | recommendation floors (50m / 64Mi) |
| `MAX_ROWS` | `50` | max rows per tool result |
| `TOKEN_TTL_SECONDS` | `3600` | approval token lifetime |
| `MIN_SAVING_USD` | `1.0` | hide smaller savings |
| `MIN_AGE_DAYS` | `3` | skip younger deployments |
| `THROTTLE_LIMIT` | `0.10` | skip containers throttled more than this |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, `SLACK_MCP_XOXP_TOKEN`, `SLACK_CHANNEL_ID` | placeholders | used to create Kubernetes Secrets, not read by Python |

## Project layout

```
START_HERE.md  CLAUDE.md  AGENTS.md  COMMANDS.md  README.md
pyproject.toml .python-version .env.example .gitignore .dockerignore Dockerfile Makefile
.claude/                    agent permissions + slash commands
docs/                       guides: IMPLEMENTATION_GUIDE, FUNCTION_INDEX, SRS_SUMMARY, ROADMAP, ...
config/                     pricing.yaml, queries.yaml
src/frugalia/               MCP server: config, log, main, core/ (clients, pricing, safety, models), tools/ (9)
webhook/                    AlertManager → agent runs (FastAPI)
kagent-cmd/                 tiny image with the kagent CLI (CronJobs)
kubernetes/                 manifests: RBAC, ModelConfigs, MCP servers, agents, cronjobs, alerts, demo
infra/                      k3d cluster script, Helm values
scripts/                    lab-up/down, port-forward, rbac-check, compare-models, 2 live helpers
tests/                      unit/, integration/ (K3D=1), evals/ (EVALS=1)
github-workflows-reference/ CI workflows, moved to .github/workflows at M9
```

## Testing

```bash
uv run pytest tests/unit/test_pricing.py -q              # one file
make test                                                # all unit tests (no cluster, no LLM)
K3D=1 uv run pytest -m integration -q                    # against the lab
EVALS=1 uv run pytest -m eval -q                         # real LLM, uses free-tier quota
```

Until files are activated, pytest collects no tests ("no tests ran") - that is expected.

## Troubleshooting

See [docs/RUNBOOK.md](docs/RUNBOOK.md): 429 rate limits, Ollama unreachable from k3d, OpenCost
showing zeros, PVC stuck Pending on k3d, port-forwards dropping.

## License

To be decided by the owner (Apache-2.0 or MIT are common choices for this kind of project).
Add a `LICENSE` file before publishing.
