# =====================================================================
# FILE:        scripts/compare-models.sh
# PURPOSE:     Asks the frugalia-rightsizing agent the same question with each of the three
#              free ModelConfigs (gemini-free, groq-free, ollama-local) and appends one row per
#              model to docs/MODEL_COMPARISON.md: did it call the right tool, time, 429 count.
#              "answer correct" is left for you to fill in by reading the answer.
# SRS:         FR-AG-2, NFR-FREE-2
# MILESTONE:   M7
# LEARN FIRST: kubectl patch --type merge, measuring time in bash (Free Ed. ch. 7)
# DEPENDS ON:  kubernetes/model-configs.yaml, agents/frugalia-rightsizing.yaml, kagent CLI
#              (verify `kagent invoke --help` flags), kube context k3d-frugalia
# USED BY:     you, once per milestone or after changing models
# FUNCTIONS:
#   use_model(model)   kubectl patch the agent's spec.declarative.modelConfig; wait 15 s.
#   ask(model)         run kagent invoke, measure seconds, count "429", check the output
#                      mentions analyze_rightsizing, append a table row.
#   main               loop over the three models, then restore gemini-free.
#     EDGE:  each run uses free-tier quota (3 runs total). Ollama runs locally (no quota).
#            Output saved to /tmp/frugalia-compare-<model>.txt for reading.
#     TEST:  docs/MODEL_COMPARISON.md gains three rows.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py scripts/compare-models.sh
#   bash scripts/compare-models.sh
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# #!/usr/bin/env bash
# set -euo pipefail
#
# AGENT="frugalia-rightsizing"
# QUESTION="${QUESTION:-Which deployments in namespace demo are over-provisioned and how much could we save per month?}"
# ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# OUT="$ROOT/docs/MODEL_COMPARISON.md"
#
# [[ "$(kubectl config current-context)" == "k3d-frugalia" ]] || { echo "wrong kube context"; exit 1; }
#
# use_model() {
#   kubectl -n kagent patch agent "$AGENT" --type merge \
#     -p "{\"spec\":{\"declarative\":{\"modelConfig\":\"$1\"}}}"
#   sleep 15  # give kagent time to reload the agent
# }
#
# ask() {
#   local model="$1" log="/tmp/frugalia-compare-$1.txt" start end tools rate_limits
#   start=$(date +%s)
#   kagent invoke --agent "$AGENT" --task "$QUESTION" >"$log" 2>&1 || true
#   end=$(date +%s)
#   rate_limits=$(grep -c "429" "$log" || true)
#   if grep -q "analyze_rightsizing" "$log"; then tools="yes"; else tools="no"; fi
#   echo "| $model | $tools | (fill in) | $((end - start))s | $rate_limits | $(date +%F), log $log |" >>"$OUT"
#   echo "$model done in $((end - start))s (see $log)"
# }
#
# for model in gemini-free groq-free ollama-local; do
#   use_model "$model"
#   ask "$model"
# done
# use_model gemini-free  # restore the default
# echo "Rows appended to $OUT - fill in the 'answer correct' column by hand."
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running it in a loop to "average" results: burns the free quota quickly.
# - Forgetting to restore gemini-free: CronJobs then run on the slow local model.
# - Judging "tools correct" only by grep: also read the log - the model may call it twice.
# =====================================================================
