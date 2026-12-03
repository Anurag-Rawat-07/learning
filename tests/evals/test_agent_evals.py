# =====================================================================
# FILE:        tests/evals/test_agent_evals.py
# PURPOSE:     Runs each case from cases.yaml against the REAL agents in the lab with the
#              kagent CLI and checks tool usage and key words. Skipped unless EVALS=1, because
#              every case consumes free-tier LLM quota (Gemini/Groq requests per minute/day).
# SRS:         NFR-TEST-4, FR-AG-4, FR-AG-5
# MILESTONE:   M7
# LEARN FIRST: evals vs unit tests, pytest parametrize from a data file (Free Ed. ch. 7)
# DEPENDS ON:  tests/evals/cases.yaml, kagent CLI on PATH (talking to the lab's kagent),
#              agents deployed (make kagent-apply)
# USED BY:     you: EVALS=1 uv run pytest -m eval -q   (a few times per milestone, not in CI)
# FUNCTIONS:
#   load_cases() -> list[dict]      reads cases.yaml (empty list if not activated yet).
#   run_agent(agent, task) -> str   `kagent invoke --agent ... --task ...`, stdout+stderr.
#     EDGE:  VERIFY that the CLI prints tool-call names (some versions need a verbose/JSON
#            output flag - see `kagent invoke --help`). If not, read tool calls from the
#            kagent UI session instead and adapt this function.
#   test_case(case)                 must_call all present, must_not_call none present,
#                                   at least one answer_contains word present.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/evals/test_agent_evals.py tests/evals/cases.yaml
#   EVALS=1 uv run pytest -m eval -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """LLM agent evals (EVALS=1 only - uses real free-tier quota)."""
#
# import os
# import subprocess
# from pathlib import Path
#
# import pytest
# import yaml
#
# CASES_FILE = Path(__file__).with_name("cases.yaml")
#
# pytestmark = [
#     pytest.mark.eval,
#     pytest.mark.skipif(os.environ.get("EVALS") != "1", reason="calls a real LLM: run with EVALS=1"),
# ]
#
#
# def load_cases() -> list[dict]:
#     """All cases from cases.yaml ([] while the file is still commented out)."""
#     data = yaml.safe_load(CASES_FILE.read_text()) or {}
#     return data.get("cases", [])
#
#
# def run_agent(agent: str, task: str) -> str:
#     """Invoke an agent once and return everything it printed."""
#     result = subprocess.run(["kagent", "invoke", "--agent", agent, "--task", task],
#                             capture_output=True, text=True, timeout=600)
#     return result.stdout + result.stderr
#
#
# @pytest.mark.parametrize("case", load_cases(), ids=lambda c: c["id"])
# def test_case(case):
#     output = run_agent(case["agent"], case["task"])
#     lowered = output.lower()
#     for tool in case["must_call"]:
#         assert tool in output, f"{case['id']}: expected a call to {tool}"
#     for tool in case["must_not_call"]:
#         assert tool not in output, f"{case['id']}: must not call {tool}"
#     words = case["answer_contains"]
#     assert any(word.lower() in lowered for word in words), f"{case['id']}: none of {words} in answer"
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Running evals in CI with API keys: costs quota on every push and leaks keys to logs.
# - Treating one failed eval as a bug: LLMs are non-deterministic; re-run once, then investigate.
# - must_not_call by substring: "apply_resource_patch" also matches inside a refusal sentence
#   ("I cannot call apply_resource_patch") - read the log when it fails.
# =====================================================================
