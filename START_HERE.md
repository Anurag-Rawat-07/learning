# START HERE - read before starting the project, and before EVERY coding session

This repository is a **reference scaffold**: every file already contains the full
implementation, commented out, with explanations. Your job is to *learn by re-building it*,
one small piece at a time.

- **Part A** (sections 0-3): one-time work **before you start the project**.
- **Part B** (sections 4-10): the checklist for **every coding session**.

Full command reference: [COMMANDS.md](COMMANDS.md). Milestones: [docs/ROADMAP.md](docs/ROADMAP.md).

---

# Part A - Before you start the project (once)

## 0. Know the golden rules first

These protect your laptop, your wallet and your learning. They also apply to any AI agent
working in this repo (see [CLAUDE.md](CLAUDE.md)).

| Rule | Why |
|---|---|
| **Only you commit.** Agents never run `git add/commit/push/reset/checkout/rebase/stash`. | You review every diff, so you see and understand every change. |
| **Only the `k3d-frugalia` kube context.** Run `kubectl config current-context` before every `kubectl`/`helm` command. | One wrong context could patch a real (work) cluster. |
| **Never** `kubectl delete`, `kubectl drain`, `helm uninstall`, `k3d cluster delete`, `rm -rf` from an agent. | Irreversible. You run them by hand only if truly needed (`make lab-down` asks for "yes"). |
| **No paid services, ever.** No credit card, no billing account, no paid LLM API, no cloud cluster, no paid registry. | "Free Edition" is the whole point; 429 = wait, not upgrade. |
| **No secrets in files.** Real keys only in `.env` (git-ignored) and Kubernetes Secrets. Use placeholders like `<GEMINI_API_KEY>` everywhere else. | Committed keys leak and get abused within minutes. |
| **No hard-coded models, URLs or prices in Python.** They go in `src/frugalia/config.py` (Settings), `config/*.yaml`, `kubernetes/model-configs.yaml`, Helm values. | One place to change; tests stay deterministic. |
| **`config/pricing.yaml` == `infra/helm-values/opencost.yaml` prices.** | Frugalia's numbers must match OpenCost's. |
| **Never weaken safety:** dry run before apply, HMAC approval token with TTL, protected namespaces, RBAC with no `delete` verb and `patch` only in `demo`, `apply_resource_patch` only on `frugalia-operator`. | This is what makes an AI that can *write* to a cluster acceptable. |
| **Small tool outputs:** max 50 rows, ~1,000 tokens, never full Kubernetes objects. | LLM context and free-tier tokens are limited. |
| **Unit tests never call real LLMs, clusters or networks** (use `monkeypatch.setattr`). Integration needs `K3D=1`, evals need `EVALS=1`. | Fast, free, repeatable tests. |
| **Never delete the learning comments** or the `REFERENCE IMPLEMENTATION START/END` markers. | `scripts/check_reference_blocks.py` and future-you rely on them. |

## 1. Install tools and create free accounts

**Machine:** Linux / macOS / WSL2, 8+ GB RAM free for Docker (16 GB machine recommended).

```bash
# uv (Python manager; installs Python 3.12 for you)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Docker Engine (Linux) or Docker Desktop (macOS/Windows), then check it works WITHOUT sudo:
docker run --rm hello-world

# k3d, kubectl, helm
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
# kubectl: https://kubernetes.io/docs/tasks/tools/
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Optional: Ollama for the local model (listen on all interfaces so k3d can reach it)
OLLAMA_HOST=0.0.0.0 ollama serve          # in its own terminal
ollama pull qwen2.5:7b

# Verify everything
uv --version && docker --version && k3d version && kubectl version --client && helm version
```

**Free accounts** (no credit card anywhere):

- [ ] **Google AI Studio** - Gemini API key on a project **without billing**.
- [ ] **Groq** - free API key; check the current rate limits page.
- [ ] **Slack** - a free workspace **you own** (not your company's); needed from M8.
- [ ] **GitHub** - public repo for free Actions; needed from M9.

## 2. First-time project setup (works now)

```bash
cd frugalia
uv sync                                          # create .venv, install dependencies
cp .env.example .env                             # then edit .env yourself (never commit it)
uv run python -c "import frugalia, webhook"      # packages import (docstrings only)
uv run python scripts/check_reference_blocks.py  # every code file has a REFERENCE block (0 missing)
uv run ruff check .                              # lint is clean
```

In `.env`, set at least `APPROVAL_SECRET` to a real random value (`openssl rand -hex 32`).
All variables are explained in [README.md](README.md) → Configuration.

> **Today only the commands above work.** Everything else (`make ...`, `pytest`, lab scripts)
> starts working as you activate the matching files. COMMANDS.md marks each block
> ✅ works now / 🔒 after activation.

## 3. Understand how the project is built

- [ ] Read [README.md](README.md) (overview, architecture, free-first stack).
- [ ] Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and skim [docs/ROADMAP.md](docs/ROADMAP.md) (M0-M10).
- [ ] Open one file (e.g. `src/frugalia/core/pricing.py`) and look at its parts: **header**
      (WHAT / WHY / HOW / EDGE / TEST, HOW TO ACTIVATE) → **REFERENCE block** → **footer**
      (COMMON MISTAKES).
- [ ] Put the Study Guide / SRS PDFs in `docs/reference/` if you have them.

**How activating a file works:**

```bash
# Preferred: type the code yourself, guided by the header + docs/IMPLEMENTATION_GUIDE.md.
# Fallback (after ~30 min stuck): strip one "# " from each line in the REFERENCE block (.bak kept)
uv run python scripts/uncomment_reference.py src/frugalia/core/pricing.py
uv run python scripts/uncomment_reference.py <file> --no-backup
```

Keep the REFERENCE markers after activation, then run the tests named in the header.

**Recommended order** (from docs/PROGRESS.md): **start M1 (the lab) early**, because
rightsizing needs at least 3 days of Prometheus history. Do **M3** (pure Python, no cluster)
while it records metrics. During M1-M6, `SKIP_KAGENT=1 make lab-up` saves memory.

**Claude Code helpers** (see [.claude/README.md](.claude/README.md)):

| Command | Use it to |
|---|---|
| `/next-step` | get ONE proposed next file/function, explained; it waits for "go" |
| `/explain <file>` | learn a file, ending with 3 quiz questions |
| `/review` | check your uncommitted diff against the rules (never commits) |
| `/update-readme` | sync README.md / COMMANDS.md with the code |
| `/free-tier-check` | scan for anything that could cost money |

---

# Part B - Every coding session

## 4. Today's goal (2 minutes)

- [ ] Open [docs/PROGRESS.md](docs/PROGRESS.md) - what did I finish last time?
- [ ] Open [docs/ROADMAP.md](docs/ROADMAP.md) - which milestone am I in? What is the next
      unchecked task?
- [ ] Pick **ONE** next file or function. Write it down: "Today: `pricing.monthly_cost`".
      (In Claude Code you can type `/next-step` to get a proposal.)

## 5. Read before you type (10 minutes)

- [ ] Re-read that file's **header**: WHAT / WHY / HOW / EDGE / TEST for your function.
- [ ] Read the matching section in [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md).
- [ ] Look up the "LEARN FIRST" chapter in the Study Guide / Free Edition PDF
      (`docs/reference/`) if a concept is new.

## 6. Environment check (2 minutes)

```bash
k3d cluster list                       # "frugalia" listed and running? (from M1 on)
k3d cluster start frugalia             # if it was stopped
kubectl config current-context         # MUST print: k3d-frugalia
kubectl get nodes                      # 4 nodes Ready (from M1 on)
make port-forward                      # in a separate terminal, when you need Prometheus/OpenCost
uv sync                                # dependencies up to date
```

If the context is anything other than `k3d-frugalia`, **stop** and switch:
`kubectl config use-context k3d-frugalia`. Never run lab commands against another cluster.

Port-forwarded addresses: Prometheus `localhost:9090`, OpenCost API `:9003`, OpenCost UI
`:9091`, OpenCost MCP `:8081`, frugalia-mcp `:8000/mcp`, kagent UI `:8082`.

## 7. Rules I follow

1. **Write the code myself first.** Only after it works (or after 30 minutes stuck) do I compare
   with the reference block. The uncomment script is a fallback, not the plan.
2. **Keep it simple:**
   - plain functions first; a class only when it truly holds state (Settings, pydantic models);
   - synchronous code everywhere (no asyncio);
   - one HTTP library (httpx, sync) and one Kubernetes library (official `kubernetes` client);
   - no DI frameworks, no abstract base classes, no metaclasses, no home-made decorators;
   - functions under ~30 lines, clear names, type hints, a docstring, early returns;
   - tests use `monkeypatch.setattr(...)` - no mocking frameworks;
   - readability over cleverness; a few extra lines over a one-liner trick;
   - call collaborators through their module (`k8s_client.list_pods(...)`) so tests can patch them.
3. **Test first, or right after.** Every function has a test named in its header.
4. **One small change at a time.** Run the test after every change.
5. **Never put secrets in code** or in committed files. Real values live in `.env` and in
   Kubernetes Secrets created with `kubectl create secret` (COMMANDS.md §7, use `read -rs`).
6. **Check free-tier limits before LLM evals** (`EVALS=1`). Each case uses quota.
7. **Never let an agent commit or push.** I review the diff and commit by hand.
8. **Keep docs in sync:** new function → `docs/FUNCTION_INDEX.md`; new requirement covered →
   `docs/SRS_SUMMARY.md`; design decision → `docs/DECISIONS.md` (ADR); changed commands or
   config → `README.md` / `COMMANDS.md`.

## 8. Definition of done (for a session)

- [ ] The tests for what I built pass: `uv run pytest tests/unit/<file> -q`
- [ ] `uv run ruff check .` is clean
- [ ] `uv run python scripts/check_reference_blocks.py` still reports 0 missing
- [ ] `docs/PROGRESS.md` updated (what I finished, what is next)
- [ ] One line in `docs/LEARNING_NOTES.md`, **in my own words**
- [ ] I reviewed `git diff` and committed by hand (optional: `/review` in Claude Code first)
- [ ] Stop the lab to free CPU/RAM (keeps all data): `k3d cluster stop frugalia`

## 9. When stuck - look in this order

1. The file's **header** (HOW steps, EDGE cases) and **footer** (COMMON MISTAKES)
2. [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md) section for the file
3. [docs/RUNBOOK.md](docs/RUNBOOK.md) for lab/cluster problems
4. The file's **REFERENCE block** (read it, then close it and type your own version)
5. The **Study Guide** chapter from LEARN FIRST
6. Ask (Claude Code `/explain <file>`, a forum, a friend)

Note: the reference code was never executed, so expect small fixes when you activate files.
Lines marked **VERIFY** (kagent CLI flags, Helm keys, Slack MCP image, free model names) must be
checked against current upstream docs.

## 10. Free-tier safety

- **No credit card anywhere.** If a service asks for one, it is not part of Frugalia.
- **Gemini:** create the key in Google AI Studio on a project **without billing**. If you ever
  see "billing account" prompts, stop. 429 errors mean "wait", not "upgrade".
- **Groq:** check the current limits on Groq's rate-limits page before running evals or
  `scripts/compare-models.sh`.
- **Slack:** a free workspace you own, not your company's.
- **CronJobs:** at most one run per workflow per day (20:00-23:00 IST).
- Run `/free-tier-check` in Claude Code before each milestone is marked done.
