# =====================================================================
# FILE:        src/frugalia/config.py
# PURPOSE:     One Settings object holding every tunable value (URLs, thresholds, file paths,
#              the approval secret). Values come from environment variables or .env, with safe
#              defaults. Nothing else in the code base hard-codes these numbers.
# SRS:         FR-DATA-3, NFR-MAINT-2, NFR-SEC-2
# MILESTONE:   M3
# LEARN FIRST: environment variables, pydantic-settings BaseSettings, functools.lru_cache
#              (Study Guide ch. 3 "Python for platform tools"; Free Ed. ch. 5 "frugalia-mcp")
# DEPENDS ON:  pydantic-settings, .env (optional)
# USED BY:     every core/* module and tool via get_settings(); tests/conftest.py fake_settings
# FUNCTIONS:
#   class Settings(BaseSettings)
#     WHAT:  typed fields with defaults; env var name = field name in UPPER CASE.
#     WHY:   a class is justified here because it holds state (the configuration).
#     HOW:   1. model_config reads .env, ignores unknown keys
#            2. protected_namespaces accepts "a,b,c" via a before-validator.
#     EDGE:  PROTECTED_NAMESPACES="kube-system, monitoring" -> spaces stripped, empties dropped.
#     TEST:  test_config.py: defaults; env override; comma list parsing.
#   get_settings() -> Settings
#     WHAT:  returns one cached Settings instance.
#     WHY:   reading .env on every call is wasteful; tests replace it with monkeypatch.
#     HOW:   1. @functools.lru_cache(maxsize=1)  2. return Settings().
#     EDGE:  after changing env vars in a test call get_settings.cache_clear().
#     TEST:  test_config.py asserts two calls return the same object.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/config.py
#   uv run pytest tests/unit/test_config.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Application settings, read from environment variables and .env."""
#
# import functools
# from typing import Annotated
#
# from pydantic import field_validator
# from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
#
# DEFAULT_PROTECTED = ["kube-system", "monitoring", "kagent", "opencost"]
#
#
# class Settings(BaseSettings):
#     """Every tunable value of frugalia-mcp. Env var = field name in upper case."""
#
#     # # env_file: also read .env in the current folder (ignored if missing).
#     # # extra="ignore": .env also holds GEMINI_API_KEY etc. that we do not model here.
#     model_config = SettingsConfigDict(env_file=".env", extra="ignore")
#
#     # # --- where data comes from ---
#     prometheus_url: str = "http://localhost:9090"
#     opencost_url: str = "http://localhost:9003"
#
#     # # --- safety ---
#     # # "change-me" is a deliberately weak default so local tests work; the Deployment
#     # # always sets APPROVAL_SECRET from a Kubernetes Secret.
#     approval_secret: str = "change-me"
#     # # NoDecode: pydantic-settings would otherwise try to json.loads() a list value from the
#     # # environment. We want the friendlier "a,b,c" format, parsed by the validator below.
#     protected_namespaces: Annotated[list[str], NoDecode] = DEFAULT_PROTECTED
#     token_ttl_seconds: int = 3600
#
#     # # --- files ---
#     pricing_file: str = "config/pricing.yaml"
#     queries_file: str = "config/queries.yaml"
#     audit_log_path: str = "audit.jsonl"
#
#     # # --- rightsizing policy ---
#     cpu_headroom: float = 1.2  # recommend p95 CPU x 1.2
#     mem_headroom: float = 1.3  # recommend p99 memory x 1.3 (memory is not compressible)
#     min_cpu_cores: float = 0.05  # never recommend below 50m
#     min_mem_bytes: int = 64 * 1024 * 1024  # never recommend below 64Mi
#     min_saving_usd: float = 1.0  # hide rows saving less than 1 USD/month (noise)
#     min_age_days: int = 3  # skip workloads younger than this (not enough history)
#     throttle_limit: float = 0.10  # skip containers throttled more than 10% of periods
#
#     # # --- output size (NFR-TOK-1) ---
#     max_rows: int = 50
#
#     @field_validator("protected_namespaces", mode="before")
#     @classmethod
#     def split_commas(cls, value: object) -> object:
#         """Turn 'a, b,c' into ['a', 'b', 'c']; leave real lists untouched."""
#         if isinstance(value, str):
#             return [part.strip() for part in value.split(",") if part.strip()]
#         return value
#
#
# @functools.lru_cache(maxsize=1)
# def get_settings() -> Settings:
#     """Return the single cached Settings instance."""
#     return Settings()
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Forgetting NoDecode: PROTECTED_NAMESPACES=kube-system,monitoring fails with a JSON error.
# - Using a mutable default list and then .append()-ing to it at runtime (shared state).
#   Treat settings as read-only.
# - Changing env vars in a test without get_settings.cache_clear() -> stale values.
# - Adding a real secret as a default value. Defaults must be placeholders.
# =====================================================================
