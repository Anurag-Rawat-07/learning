# Learning Notes

Write one line per session, **in your own words**. Answer the self-check questions when you
finish the matching milestone - if you cannot, re-read the Study Guide chapter.

## Session log

| Date | What I learned (one line, my words) |
|---|---|
| | |

---

## Module 1 - Tooling: uv, Docker, k3d, Make
1. What does `uv sync` do with `pyproject.toml`, and where does it put packages?
2. Why can a k3d cluster use a local image without pushing it to a registry?
3. Why do Makefile recipes need a TAB, and what does `.PHONY` do?

## Module 2 - Kubernetes objects
1. What is the difference between a resource request and a limit, and which one does the scheduler use?
2. How does a Deployment find its pods (selector vs labels)?
3. What do a taint and a toleration do together? Why does the spot node have a taint?

## Module 3 - Python for platform tools
1. Why is `Settings` a class but `monthly_cost` a plain function?
2. What does `functools.lru_cache` give `get_settings()`, and why do tests call `cache_clear()`?
3. Why do tools call `k8s_client.list_pods(...)` instead of importing `list_pods` directly?

## Module 4 - Prometheus & PromQL
1. What does `rate(container_cpu_usage_seconds_total[5m])` measure, and in which unit?
2. Why p95 for CPU but p99 for memory?
3. Why are templates filled with `str.replace` instead of `str.format`?

## Module 5 - FinOps basics and OpenCost
1. Why does Frugalia price requests instead of usage?
2. Why divide bytes by 1e9 (GB) and not 1024³ (GiB)?
3. How much does the checkout demo cost per month before and after rightsizing, and how did you get the numbers?

## Module 6 - MCP and FastMCP
1. What three things does FastMCP read from a Python function to build a tool?
2. Why must every tool result stay small, and how does Frugalia enforce it?
3. What is the difference between `readOnlyHint` and `destructiveHint`?

## Module 7 - Safe automation and kagent
1. Why is the approval token bound to a digest of the exact change?
2. Name three independent barriers that stop Frugalia from deleting a PVC.
3. What is the honest limitation of the token flow, and which ADR addresses it?

## Module 8 - Automation, alerting and CI
1. Why does the webhook answer 202 and run the agent in the background?
2. Why must the webhook run as exactly one replica?
3. Why does CI run only `-m "not integration and not eval"` tests, with no API keys?
