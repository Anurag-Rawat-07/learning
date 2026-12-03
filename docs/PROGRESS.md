# Progress

Scaffold created 2026-12-03 (M0 - reference scaffold, nothing activated yet).

## Scaffold log
- Scaffold: root live files (pyproject.toml, .python-version, .env.example, .gitignore, .dockerignore) done
- Scaffold: root Dockerfile + Makefile done
- Scaffold: scripts/ live helpers (uncomment_reference.py, check_reference_blocks.py) done
- Scaffold: .claude/ done
- Scaffold: config/ done
- Scaffold: src/frugalia/ (config, log, main, core/*) done
- Scaffold: src/frugalia/tools/ (9 tools) done
- Scaffold: webhook/ done
- Scaffold: kagent-cmd/ done
- Scaffold: kubernetes/ (core manifests, agents, cronjobs, alerts, webhook, demo-workloads) done
- Scaffold: infra/ done
- Scaffold: scripts/ (shell references) done
- Scaffold: tests/ (unit, integration, evals) done
- Scaffold: github-workflows-reference/ done
- Scaffold: root guides (START_HERE, CLAUDE, AGENTS, README, COMMANDS) done
- Scaffold: docs/ done
- Checks: `uv sync` OK, `import frugalia, webhook` OK, check_reference_blocks 0 missing, ruff clean

## Notes from the scaffold session (read once)
- **SRS PDF was not present** - requirement IDs in headers and `docs/SRS_SUMMARY.md` were
  reconstructed. Reconcile them when you add the PDF to `docs/reference/`.
- **Reference code was not executed** (by design nothing runs yet). It was checked by reading
  only - expect small fixes when you activate files; the unit tests will show them.
- Additions beyond the prompt (kept small, explained in headers):
  `k8s_client.list_pvcs/list_services/list_pvs/list_nodes/list_pdbs/container_requests/age_days`
  (so tests can monkeypatch plain functions), `tests/conftest.py::plain()` (FastMCP may wrap
  tools), `COMMANDS.md` (all setup/start commands), `[tool.ruff.lint] extend-ignore = ["RUF100"]`
  in pyproject.toml (noqa markers inside commented code), `docs/reference/.gitkeep`.
- `analyze_rightsizing` keeps rows below `min_saving_usd` when they carry a note (so the
  `no-requests` demo app is reported). This is a small, deliberate extension of the spec.
- Many external details must be **verified against current docs** when activating (marked
  VERIFY in the files): kagent CLI install + `invoke` flags + controller URL env var, kagent
  Helm chart location, OpenCost Helm keys and MCP path, Slack MCP image/env names, free model
  names in model-configs.yaml.

## Open decisions
- **Tool output size (M5):** the prompt asked that 50-row results be < 4,000 chars; 50
  rightsizing rows are ~13,000 chars. `test_tool_output_size.py` checks typical results
  (10 rows) < 4,000 chars and max results < 24,000 chars. Decide: keep this, or lower
  `MAX_ROWS` to ~15 to meet ~1,000 tokens at the maximum.
- **ADR-004 (M7):** who approves patches - kagent UI, Slack button or CLI.

## Next: M1
Start the lab early (rightsizing needs ≥ 3 days of metrics), then do M3 while it records.
See `docs/ROADMAP.md` → M1 and `START_HERE.md`.
