---
description: Scan the repo for anything that could cost money or break the free-first rules
---

Scan the repository (skip `.venv/`, `.env`, `docs/reference/`) and report findings in a table
`file:line | problem | fix`:

1. **Paid services as defaults**: BigQuery, Cloud SQL, managed Prometheus, paid LLM endpoints
   (api.openai.com, api.anthropic.com, Vertex AI), GKE/EKS/AKS, container registries that bill.
2. **Hard-coded values that belong in config**: model names outside `kubernetes/model-configs.yaml`,
   URLs outside Settings/manifests, unit prices outside `config/pricing.yaml` and
   `infra/helm-values/opencost.yaml` (and check those two still match each other).
3. **Unmocked LLM or network calls in unit tests**: any test under `tests/unit/` that does not
   monkeypatch `prometheus_client.query/run_named`, `k8s_client.*`, or `invoke_agent`.
   Eval tests must be marked `@pytest.mark.eval` and skip unless `EVALS=1`.
4. **Oversized tool outputs**: tools returning full Kubernetes objects or more than
   `max_rows` (50) rows; missing `limit`/`max_rows` handling.
5. **Secrets**: anything that looks like a key or token (`AIza`, `gsk_`, `xoxp-`, `xoxb-`).
6. **CronJob/alert frequency**: schedules that would exceed free-tier quotas (more than a few
   agent runs per day).

End with a one-line verdict: "free-tier safe" or "N issues to fix". Do not change files unless
asked. Never run git commands that change state.
