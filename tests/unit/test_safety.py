# =====================================================================
# FILE:        tests/unit/test_safety.py
# PURPOSE:     Proves the safety guards: approval tokens are bound to one digest, expire, and
#              reject garbage; protected namespaces raise; drastic memory cuts raise.
# SRS:         FR-RM-3, FR-RM-4, FR-RM-6, NFR-SEC-4, NFR-SEC-5
# MILESTONE:   M3
# LEARN FIRST: pytest.raises, testing time-dependent code by injecting `issued`
#              (Study Guide ch. 7 "Safe automation")
# DEPENDS ON:  src/frugalia/core/safety.py, tests/conftest.py fake_settings
# USED BY:     make test / CI
# FUNCTIONS:
#   test_token_valid_for_same_digest / test_token_invalid_for_other_digest /
#   test_token_expired (issued 2 h ago, TTL 1 h) / test_token_malformed (parametrized) /
#   test_digest_ignores_key_order / test_protected_namespace_raises /
#   test_large_memory_cut_raises / test_floor_raises / test_normal_change_ok
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_safety.py
#   uv run pytest tests/unit/test_safety.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for frugalia.core.safety."""
#
# import time
#
# import pytest
# from fastmcp.exceptions import ToolError
#
# from frugalia.core.safety import (
#     change_digest,
#     ensure_not_protected,
#     guard_large_change,
#     make_token,
#     verify_token,
# )
#
# MI = 1024 * 1024
# PATCH = {"spec": {"cpu": "150m", "memory": "256Mi"}}
#
#
# def test_token_valid_for_same_digest(fake_settings):
#     digest = change_digest("demo", "checkout", PATCH)
#     assert verify_token(make_token(digest), digest)
#
#
# def test_token_invalid_for_other_digest(fake_settings):
#     token = make_token(change_digest("demo", "checkout", PATCH))
#     other = change_digest("demo", "checkout", {"spec": {"cpu": "10m", "memory": "64Mi"}})
#     assert not verify_token(token, other)
#
#
# def test_token_expired(fake_settings):
#     digest = change_digest("demo", "checkout", PATCH)
#     old = make_token(digest, issued=int(time.time()) - 7200)
#     assert not verify_token(old, digest)
#
#
# @pytest.mark.parametrize("token", ["", "abc", "123", "x.y", "1.2.3", ".", "-5.abc"])
# def test_token_malformed(fake_settings, token):
#     assert not verify_token(token, change_digest("demo", "checkout", PATCH))
#
#
# def test_digest_ignores_key_order():
#     a = change_digest("demo", "x", {"a": 1, "b": 2})
#     b = change_digest("demo", "x", {"b": 2, "a": 1})
#     assert a == b
#
#
# def test_protected_namespace_raises(fake_settings):
#     with pytest.raises(ToolError):
#         ensure_not_protected("kube-system")
#     ensure_not_protected("demo")  # no exception
#
#
# def test_large_memory_cut_raises(fake_settings):
#     with pytest.raises(ToolError):
#         guard_large_change(1.0, 1024 * MI, 0.5, 128 * MI)  # 87.5% cut
#
#
# def test_floor_raises(fake_settings):
#     with pytest.raises(ToolError):
#         guard_large_change(0.1, 128 * MI, 0.01, 128 * MI)  # 10m < 50m floor
#
#
# def test_normal_change_ok(fake_settings):
#     guard_large_change(1.0, 1024 * MI, 0.15, 256 * MI)  # exactly 25% -> allowed
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Using time.sleep to test expiry: inject `issued` instead (fast and deterministic).
# - Testing only the happy path: the malformed cases are where security bugs hide.
# =====================================================================
