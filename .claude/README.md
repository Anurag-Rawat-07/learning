# `.claude/` - settings and commands for coding agents

This folder configures Claude Code (and documents the same rules for any other agent) when it
works in this repository. The human owner is learning; agents explain, the owner decides,
and **only the owner commits**.

## `settings.json` - permission rules

### Denied (the agent can never run these, even if asked)

| Rule | Why |
|---|---|
| `Bash(git add:*)`, `Bash(git commit:*)`, `Bash(git push:*)` | The owner reviews every diff and commits by hand. An agent committing would hide changes from the learner. |
| `Bash(git reset:*)` | Can silently throw away the owner's uncommitted work. |
| `Bash(kubectl delete:*)` | Frugalia's core promise is "never deletes". Agents must not delete lab objects either - recreate the lab with `make lab-up` instead. |
| `Bash(kubectl drain:*)` | Draining evicts every pod on a node; in a 4-node lab that can break Prometheus/kagent mid-session. |
| `Bash(helm uninstall:*)` | Removes Prometheus/OpenCost/kagent and their data. The owner does this by hand if needed. |
| `Bash(k3d cluster delete:*)` | Destroys the whole lab. Only `scripts/lab-down.sh`, run by the owner, does this. |
| `Bash(rm -rf:*)` | Recursive deletes are irreversible; a typo can wipe the repo. |
| `Read(./.env)`, `Read(./.env.*)` | `.env` holds real API keys. Agents must never read, print or copy them. (`.env.example` has only placeholders - it is matched by `.env.*` too, so open it yourself if an agent needs to see it.) |

### Allowed without prompting

| Rule | Why |
|---|---|
| `Bash(uv sync)` | Installs dependencies from `pyproject.toml`; safe and repeatable. |
| `Bash(uv run:*)` | Runs tests, ruff, mypy, helper scripts inside the project venv. |
| `Bash(kubectl get:*)`, `Bash(kubectl describe:*)` | Read-only inspection of the lab. |
| `Bash(kubectl config current-context)` | Lets the agent confirm it is on `k3d-frugalia` before anything else. |
| `Bash(kubectl auth can-i:*)` | Read-only RBAC checks (NFR-SEC-1). |
| `Bash(make lint)`, `Bash(make test)` | Unit tests and linters - no cluster, no LLM, no keys. |

Everything else (e.g. `kubectl apply`, `helm install`, `docker build`) asks the owner first.

## `commands/` - slash commands

| Command | What it does |
|---|---|
| `/next-step` | Reads START_HERE.md + docs/PROGRESS.md, proposes ONE next file/function, explains the concepts, waits for "go". |
| `/explain <file>` | Teaches a file (purpose, each function, design reasons) and ends with 3 quiz questions. |
| `/review` | Checks `git diff` against CLAUDE.md and the simplicity rules; outputs a checklist. Never commits. |
| `/update-readme` | Brings README.md (status, commands, config table) in line with the code. |
| `/free-tier-check` | Scans for paid services, hard-coded models/URLs/prices, unmocked LLM calls and oversized tool outputs. |
