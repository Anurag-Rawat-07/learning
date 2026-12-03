# =====================================================================
# FILE:        tests/unit/test_apply_patch.py
# PURPOSE:     Tests the two-phase write path: the dry run calls the API with dry_run="All" and
#              returns a token; the real patch happens only with a valid token for the SAME
#              change; an audit line is written; protected namespaces are refused.
# SRS:         FR-RM-1, FR-RM-3, FR-RM-4, FR-RM-5, NFR-SEC-5
# MILESTONE:   M7
# LEARN FIRST: test doubles built from SimpleNamespace + a list that records calls
#              (Study Guide ch. 3 "Testing")
# DEPENDS ON:  src/frugalia/tools/apply_resource_patch.py, k8s_client.apps_api (faked),
#              tests/conftest.py
# USED BY:     make test / CI
# FUNCTIONS:
#   fake_api (fixture)            apps_api() returns an object whose patch_* records kwargs.
#   test_dry_run_returns_token    status dry_run_ok, one call with dry_run="All", no audit file.
#   test_apply_with_valid_token   second call applies (no dry_run kwarg) and writes one audit line.
#   test_invalid_token_refused    ToolError, no real patch.
#   test_token_for_other_change   token from 150m/256Mi used for 200m/256Mi -> ToolError.
#   test_protected_namespace      ToolError before any API call.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_apply_patch.py
#   uv run pytest tests/unit/test_apply_patch.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for the apply_resource_patch tool."""
#
# import json
# from pathlib import Path
# from types import SimpleNamespace
#
# import pytest
# from fastmcp.exceptions import ToolError
#
# from frugalia.core import k8s_client
# from frugalia.tools.apply_resource_patch import apply_resource_patch
# from tests.conftest import make_container, make_deployment, plain
#
# ARGS = ("demo", "checkout", "nginx", "150m", "256Mi")
#
#
# @pytest.fixture
# def fake_api(monkeypatch, fake_settings):
#     """apps_api() replacement that records every patch call's keyword arguments."""
#     calls: list[dict] = []
#     deployment = make_deployment("checkout", containers=[make_container("nginx", "1", "1Gi")])
#     api = SimpleNamespace(
#         read_namespaced_deployment=lambda name, ns: deployment,
#         patch_namespaced_deployment=lambda name, ns, body, **kwargs: calls.append(kwargs),
#     )
#     monkeypatch.setattr(k8s_client, "apps_api", lambda: api)
#     return calls
#
#
# def test_dry_run_returns_token(fake_api, fake_settings):
#     result = plain(apply_resource_patch)(*ARGS)
#     assert result.status == "dry_run_ok"
#     assert result.approval_token
#     assert fake_api == [{"dry_run": "All"}]
#     assert result.before["requests"] == {"cpu": "1", "memory": "1Gi"}
#     assert not Path(fake_settings.audit_log_path).exists()
#
#
# def test_apply_with_valid_token(fake_api, fake_settings):
#     token = plain(apply_resource_patch)(*ARGS).approval_token
#     result = plain(apply_resource_patch)(*ARGS, approval_token=token)
#     assert result.status == "applied"
#     assert fake_api[-1] == {}  # real patch: no dry_run
#     lines = Path(fake_settings.audit_log_path).read_text().splitlines()
#     assert len(lines) == 1
#     entry = json.loads(lines[0])
#     assert entry["deployment"] == "checkout" and entry["token_id"] == token.split(".")[0]
#
#
# def test_invalid_token_refused(fake_api):
#     with pytest.raises(ToolError):
#         plain(apply_resource_patch)(*ARGS, approval_token="123.notasignature")
#     assert {} not in fake_api  # never applied
#
#
# def test_token_for_other_change_refused(fake_api):
#     token = plain(apply_resource_patch)(*ARGS).approval_token
#     with pytest.raises(ToolError):
#         plain(apply_resource_patch)("demo", "checkout", "nginx", "200m", "256Mi", approval_token=token)
#
#
# def test_protected_namespace_refused(fake_api):
#     with pytest.raises(ToolError):
#         plain(apply_resource_patch)("kube-system", "coredns", "coredns", "100m", "128Mi")
#     assert fake_api == []
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Asserting only on status: also assert WHICH API call happened (dry run vs real).
# - Reusing one token across tests: each test gets fresh settings (new tmp audit file).
# - Letting the fake read_namespaced_deployment ignore the container name: test the
#   "container not found" path too if you extend this file.
# =====================================================================
