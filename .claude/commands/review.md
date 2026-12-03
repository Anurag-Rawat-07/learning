---
description: Review the current uncommitted changes against CLAUDE.md and the simplicity rules
---

Review the owner's current changes. You may run `git diff` and `git status` to READ the changes
(read-only). You must NEVER run `git add`, `git commit`, `git push`, `git reset` or any other
command that changes git state.

Check every changed file and output a checklist with ✅ / ❌ and a one-line reason:

**Safety (CLAUDE.md)**
- [ ] No secrets, tokens, real emails, project IDs or API keys
- [ ] No paid services added; no hard-coded model names, URLs or prices outside config/Settings
- [ ] Safety intact: dry-run first, approval token bound to the change, protected namespaces,
      no `delete` verbs in RBAC, only frugalia-operator has `apply_resource_patch`
- [ ] Tool outputs stay under ~1,000 tokens (max 50 rows)
- [ ] Unit tests do not call real LLMs, clusters or networks

**Simplicity**
- [ ] Plain functions; classes only for state (Settings, pydantic models)
- [ ] Synchronous code (no asyncio), httpx sync, official kubernetes client
- [ ] No DI frameworks, ABCs, metaclasses or home-made decorators
- [ ] Functions under ~30 lines, type hints, docstring, early returns
- [ ] Tests use `monkeypatch.setattr` only

**Housekeeping**
- [ ] Learning comments kept
- [ ] Tests added/updated and passing (`make test`), `uv run ruff check .` clean
- [ ] `docs/PROGRESS.md` updated; README updated if commands/config changed

Finish with "Suggested fixes" (numbered, smallest first). Do not apply them unless asked.
Remind the owner that they commit by hand.
