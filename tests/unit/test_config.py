# =====================================================================
# FILE:        tests/unit/test_config.py
# PURPOSE:     Checks Settings defaults, environment overrides, the comma-separated
#              PROTECTED_NAMESPACES format and that get_settings() is cached.
# SRS:         FR-DATA-3, NFR-MAINT-2
# MILESTONE:   M3
# LEARN FIRST: pytest basics, monkeypatch.setenv (Study Guide ch. 3 "Testing")
# DEPENDS ON:  src/frugalia/config.py
# USED BY:     make test / CI
# FUNCTIONS:
#   test_defaults            Settings(_env_file=None) has the documented defaults.
#   test_env_override        CPU_HEADROOM=1.5 -> cpu_headroom == 1.5.
#   test_comma_list          "a, b,c" -> ["a", "b", "c"].
#   test_get_settings_cached two calls return the same object.
#     EDGE:  _env_file=None so a local .env cannot change the defaults under test.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_config.py
#   uv run pytest tests/unit/test_config.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for frugalia.config."""
#
# from frugalia.config import Settings, get_settings
#
#
# def test_defaults(monkeypatch):
#     monkeypatch.delenv("PROTECTED_NAMESPACES", raising=False)
#     monkeypatch.delenv("CPU_HEADROOM", raising=False)
#     settings = Settings(_env_file=None)
#     assert settings.cpu_headroom == 1.2
#     assert settings.mem_headroom == 1.3
#     assert settings.max_rows == 50
#     assert settings.min_mem_bytes == 64 * 1024 * 1024
#     assert settings.protected_namespaces == ["kube-system", "monitoring", "kagent", "opencost"]
#
#
# def test_env_override(monkeypatch):
#     monkeypatch.setenv("CPU_HEADROOM", "1.5")
#     assert Settings(_env_file=None).cpu_headroom == 1.5
#
#
# def test_comma_list(monkeypatch):
#     monkeypatch.setenv("PROTECTED_NAMESPACES", "a, b,c,")
#     assert Settings(_env_file=None).protected_namespaces == ["a", "b", "c"]
#
#
# def test_get_settings_cached():
#     get_settings.cache_clear()
#     assert get_settings() is get_settings()
#     get_settings.cache_clear()
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Not passing _env_file=None: a developer's .env makes the test pass locally and fail in CI.
# - Leaving a cached Settings behind: always cache_clear() when you touch get_settings.
# =====================================================================
