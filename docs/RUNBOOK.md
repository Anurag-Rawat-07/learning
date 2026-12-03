# Runbook

Operational how-to for the lab. Always start with `kubectl config current-context` →
`k3d-frugalia`.

## Start / stop the lab

```bash
make lab-up                     # first time (or after lab-down); idempotent
k3d cluster start frugalia      # after a stop / reboot
k3d cluster stop frugalia       # end of day - keeps all data (Prometheus history!)
make lab-down                   # destroy everything (asks for "yes")
kubectl get pods -A             # health overview
```

## Port-forwards

```bash
make port-forward               # Prometheus :9090, OpenCost :9003 (UI :9091, MCP :8081),
                                # frugalia-mcp :8000, kagent UI :8082 - Ctrl+C stops all
```
Port-forwards die when the target pod restarts - re-run the script.

## Trigger a CronJob manually

```bash
kubectl get cronjobs -n kagent
kubectl create job -n kagent --from=cronjob/frugalia-rightsizing-audit manual-rs-$(date +%s)
kubectl get jobs -n kagent
kubectl logs -n kagent job/<job-name>
```
Each manual run uses free-tier LLM quota.

## Read logs

```bash
kubectl -n kagent logs deploy/frugalia-mcp --tail=100          # tool calls, Prometheus retries
kubectl -n kagent logs deploy/alert-webhook --tail=100         # alerts received, agent runs
kubectl -n kagent get agents                                   # agent status
kubectl -n kagent logs deploy/kagent-controller --tail=100     # verify deployment name
kubectl -n kagent exec deploy/frugalia-mcp -- cat /data/audit.jsonl   # applied patches
```
Agent conversations (with tool calls) are easiest to read in the kagent UI.

## Common failures and fixes

### 429 Too Many Requests (Gemini / Groq)
- **Cause:** free-tier requests-per-minute or per-day limit.
- **Fix:** wait (the webhook retries after 30 s and 60 s); don't trigger jobs back to back;
  switch the agent to another ModelConfig (`groq-free` or `ollama-local`):
  `kubectl -n kagent patch agent frugalia-rightsizing --type merge -p '{"spec":{"declarative":{"modelConfig":"groq-free"}}}'`.
- **Never** enable billing to "fix" it.

### Ollama unreachable from k3d
- **Symptom:** connection refused to `host.k3d.internal:11434`.
- **Fix:** start Ollama listening on all interfaces: `OLLAMA_HOST=0.0.0.0 ollama serve`; check
  the host firewall; test from a pod:
  `kubectl run curl --rm -it --image=curlimages/curl --restart=Never -- curl -s http://host.k3d.internal:11434/api/tags`.
- Make sure the model in `ollama-local` is pulled (`ollama list`).

### OpenCost shows zeros
- **Causes:** OpenCost cannot reach Prometheus; too little data yet; wrong values keys.
- **Fix:** check `opencost.prometheus.internal` service name/port
  (`prometheus-kube-prometheus-prometheus.monitoring:9090`); wait 15-20 minutes after install;
  `kubectl -n opencost logs deploy/opencost`; re-check keys with `helm show values opencost/opencost`.

### PVC stuck Pending on k3d
- **This is expected** for `old-reports-data`: the default `local-path` StorageClass uses
  `WaitForFirstConsumer`, so a PVC without a pod is never bound. Frugalia reports Pending PVCs
  on purpose (on clouds they can still bill).
- For other PVCs: check `kubectl describe pvc <name> -n <ns>` events.

### frugalia-mcp CrashLoopBackOff
- Missing secret `frugalia-secrets` or ConfigMap `frugalia-config` → `make deploy` creates the
  ConfigMap; create the secret (COMMANDS.md §7).
- `ErrImageNeverPull` / `ImagePullBackOff` → `make build import`.

### Agent answers without calling tools
- The model may not support tool calling well (common with small local models) → switch
  ModelConfig; check `kubectl get remotemcpservers -n kagent -o yaml` lists the tools.

### Rightsizing returns only "skipped"
- Deployments younger than `MIN_AGE_DAYS` (3) or no metrics yet. Wait, or for a local demo run
  `MIN_AGE_DAYS=0 make run-local` (never change it in the cluster permanently).

### RBAC check fails
- Re-apply `kubernetes/rbac.yaml`; make sure you test with
  `--as=system:serviceaccount:kagent:frugalia-mcp`.
