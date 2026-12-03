# =====================================================================
# FILE:        src/frugalia/log.py
# PURPOSE:     Minimal logging setup: one call configures the root logger with a JSON-like
#              line format that is easy to read in `kubectl logs` and easy to grep. Named
#              log.py (not logging.py) so it never shadows Python's standard `logging` module.
# SRS:         NFR-OBS-1
# MILESTONE:   M3
# LEARN FIRST: the stdlib logging module (loggers, levels, basicConfig, format strings)
#              (Study Guide ch. 3 "Python for platform tools")
# DEPENDS ON:  logging (stdlib)
# USED BY:     main.py (setup_logging), core/prometheus_client.py, core/safety.py,
#              webhook/main.py and webhook/agent_invoker.py (get_logger)
# FUNCTIONS:
#   setup_logging(level: str = "INFO") -> None
#     WHAT:  configures the root logger once.
#     WHY:   every module then just calls get_logger(__name__).
#     HOW:   1. logging.basicConfig(level, format=LOG_FORMAT, force=True).
#     EDGE:  force=True replaces handlers uvicorn/pytest may have added; unknown level -> ValueError.
#     TEST:  none (trivial); exercised by every module that logs.
#   get_logger(name: str) -> logging.Logger
#     WHAT:  thin wrapper around logging.getLogger.
#     WHY:   one import path for all modules; easy to change later.
#     HOW:   return logging.getLogger(name).
#     EDGE:  none.
#     TEST:  none.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py src/frugalia/log.py
#   uv run python -c "from frugalia.log import setup_logging, get_logger; setup_logging(); get_logger('x').info('hi')"
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Logging helpers. Named log.py to avoid clashing with the stdlib 'logging' module."""
#
# import logging
#
# # # A "JSON-like" line. Not strict JSON (a message containing quotes would break a parser),
# # # but readable and greppable. Switch to a real JSON formatter only if you need one.
# LOG_FORMAT = '{"ts": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "msg": "%(message)s"}'
#
#
# def setup_logging(level: str = "INFO") -> None:
#     """Configure the root logger with LOG_FORMAT at the given level."""
#     logging.basicConfig(level=level.upper(), format=LOG_FORMAT, force=True)
#
#
# def get_logger(name: str) -> logging.Logger:
#     """Return a named logger (call with __name__)."""
#     return logging.getLogger(name)
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Naming the file logging.py: `import logging` anywhere in the package then imports YOUR file.
# - Calling setup_logging() at import time in library modules; only main() should call it.
# - Logging secrets or approval tokens. Log token ids (the issued timestamp), never the token.
# - Using print() in the MCP server: stdout noise ends up in container logs without levels.
# =====================================================================
