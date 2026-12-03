# Architecture Decision Records

## ADR-001 - Free-first stack
**Status:** accepted
**Context:** Frugalia is a learning project that must cost nothing and need no credit card.
**Decision:** k3d instead of a cloud cluster; kube-prometheus-stack; OpenCost with custom
pricing; kagent; free LLM tiers (Gemini via AI Studio, Groq) plus local Ollama; free Slack
workspace; GitHub Actions on a public repo; images loaded with `k3d image import` (no registry).
**Consequences:** spot nodes and load balancers are simulated (labels/taints, klipper-lb); prices
are illustrative; free-tier rate limits (429) shape the automation design (one run per workflow
per night, dedupe, backoff).

## ADR-002 - OpenCost instead of BigQuery billing export
**Status:** accepted
**Context:** Real GCP cost data comes from the billing export to BigQuery, which needs a billing
account and incurs query costs.
**Decision:** use OpenCost with custom prices identical to `config/pricing.yaml`. Frugalia's own
numbers are computed in Python from requests × prices; OpenCost is an independent cross-check
(and offers an MCP server the agents can query).
**Consequences:** no invoices to reconcile; numbers are "what it would cost at these prices".
Prices must be kept in sync in two files.

## ADR-003 - One agent per workflow
**Status:** accepted
**Context:** One "do-everything" agent would see all nine tools, including the write tool.
**Decision:** five agents: four read-only reporters (rightsizing, zombies, spot, binpacking),
each with 2-4 tools, and `frugalia-operator`, the only one with `apply_resource_patch`.
**Consequences:** smaller prompts (cheaper, fewer wrong tool calls), easy per-workflow evals,
a minimal write path to audit. Users must pick the right agent (reporters redirect politely).

## ADR-004 - Who approves patches?
**Status:** **open - decide at M7**
**Context:** `apply_resource_patch` returns an approval token in the dry-run result. The LLM sees
it, so a misbehaving model could send it back without asking. The system prompt forbids that,
but a prompt is not a security boundary.
**Options:**
1. **kagent UI only** - rely on the operator prompt + (if available in your kagent version)
   kagent's built-in tool-approval / human-in-the-loop feature for `apply_resource_patch`.
   Simple; enforcement depends on kagent.
2. **Slack button** - the dry run posts the diff to Slack with an "Approve" button; a small
   endpoint (e.g. in the webhook) receives the click and calls the apply path itself. The token
   never reaches the model. More code (Slack interactivity, request signing).
3. **CLI** - the human runs `frugalia approve <token>` (a tiny script that calls the MCP tool
   with the token). The model only ever performs dry runs.
**Decision:** _to be recorded at M7._
**Consequences:** whichever option is chosen, keep RBAC (`patch` in `demo` only) as the second
barrier and the audit log as the record.

## ADR-005 - Simple synchronous code
**Status:** accepted
**Context:** The owner is learning; the load is tiny (a few tool calls per night).
**Decision:** plain functions, sync code (no asyncio), httpx sync, the official `kubernetes`
client, pydantic models, `monkeypatch`-based tests; no DI frameworks, ABCs, metaclasses or
custom decorators; functions under ~30 lines.
**Consequences:** easy to read, test and debug; FastMCP/FastAPI run sync handlers in worker
threads, which is plenty for this load. Revisit only with a measured performance problem.
