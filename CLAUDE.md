# CLAUDE.md - rules for coding agents in this repository

## Project summary

Frugalia (Free Edition) is a Kubernetes-native AI FinOps assistant that runs for free on a
laptop: a k3d lab (1 server + 3 agents, agent-2 is a fake spot pool), kube-prometheus-stack,
OpenCost (custom pricing + MCP), kagent with five agents (four read-only reporters plus
`frugalia-operator`, the only one allowed to use `apply_resource_patch`), three free
ModelConfigs (Gemini, Groq, Ollama), our Python MCP server `frugalia-mcp` (FastMCP, 9 tools),
an AlertManager webhook, and Slack reporting.

**The repository is a learning scaffold.** Every implementation is written as commented-out
reference code inside `# ===== REFERENCE IMPLEMENTATION START/END =====` blocks. The owner is
learning and activates files milestone by milestone (`docs/ROADMAP.md`). Your role is to
**teach and assist**, not to race ahead.

## Hard rules

1. **NEVER run git commands that change state** - no `git add`, `commit`, `push`, `reset`,
   `checkout`, `rebase`, `stash`, `branch -D`. Reading (`git status`, `git diff`, `git log`) is
   fine. **The owner commits.**
2. **Never touch any kube context except `k3d-frugalia`.** Run
   `kubectl config current-context` before any kubectl/helm command and stop if it differs.
3. **Never** run `kubectl delete`, `kubectl drain`, `helm uninstall`, `k3d cluster delete`, or
   `rm -rf`. Suggest the command to the owner instead.
4. **Never add paid services** (BigQuery, managed Prometheus, paid LLM APIs, cloud clusters,
   paid registries) - not even as an option "for later".
5. **Never hard-code** model names, URLs or prices in Python. They belong in `Settings`
   (`src/frugalia/config.py`), `config/*.yaml`, `kubernetes/model-configs.yaml` and the Helm
   values. `config/pricing.yaml` and `infra/helm-values/opencost.yaml` must stay equal.
6. **Never weaken safety:** dry run before apply; approval token bound to the exact change
   (HMAC of the digest, with TTL); protected namespaces; RBAC without any `delete` verb and with
   `patch` only in `demo`; `apply_resource_patch` only on `frugalia-operator`.
7. **Tool outputs stay small:** compact rows, max `max_rows` (50), ~1,000 tokens typical.
   Never return full Kubernetes objects.
8. **Never call real LLMs, clusters or networks in unit tests.** Use `monkeypatch.setattr`.
   Integration tests need `K3D=1`; evals need `EVALS=1`.
9. **Never write secrets** (keys, tokens, emails, project IDs). Use placeholders like
   `<GEMINI_API_KEY>`. Do not read `.env`.
10. **Never delete the learning comments** (headers, explanatory `# #` comments, footers).

## Simplicity rules (apply to every line of code)

- Plain functions first. A class only when it truly holds state (e.g. Settings, pydantic models).
- Synchronous code everywhere (no asyncio). FastMCP and FastAPI both accept sync functions.
- One HTTP library: httpx (sync). One Kubernetes library: the official `kubernetes` client.
- No dependency-injection frameworks, no abstract base classes, no metaclasses, no decorators
  we write ourselves (except FastMCP's `@mcp.tool` and FastAPI's route decorators).
- Functions under ~30 lines, clear names, type hints, a docstring, early returns.
- Tests replace module functions with `monkeypatch.setattr(...)` - no mocking frameworks
  beyond pytest's built-ins.
- Prefer readability over cleverness; prefer a few extra lines over a one-liner trick.
- Call collaborators through their module (`k8s_client.list_pods(...)`) so tests can patch them.

## Working with reference files

- When activating a file, follow its **HOW TO ACTIVATE** section. Prefer guiding the owner to
  type the code; use `uv run python scripts/uncomment_reference.py <file>` only when asked.
- Keep the REFERENCE markers after activation (`scripts/check_reference_blocks.py` relies on them).
- After activation, run the tests listed in the header.

## Keeping docs in sync

- Update `README.md`, `COMMANDS.md` and `docs/PROGRESS.md` whenever commands, configuration or
  status change.
- New function → add it to `docs/FUNCTION_INDEX.md`. New requirement coverage →
  `docs/SRS_SUMMARY.md`. New design decision → `docs/DECISIONS.md` (ADR format).

## How to talk to the owner

The owner is learning. **Explain WHY**, not just what: name the concept, say why the design
is this way, point to the header/guide section. Propose one small step at a time and wait for
confirmation before large changes. Useful commands: `/next-step`, `/explain`, `/review`,
`/update-readme`, `/free-tier-check` (see `.claude/README.md`).
