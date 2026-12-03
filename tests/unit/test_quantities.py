# =====================================================================
# FILE:        tests/unit/test_quantities.py
# PURPOSE:     Pins the Kubernetes quantity helpers: parse_cpu, parse_mem, fmt_cpu, fmt_mem,
#              including rounding UP and the float-noise case 0.15 -> "150m".
# SRS:         FR-DATA-1, FR-RS-2
# MILESTONE:   M3
# LEARN FIRST: pytest.mark.parametrize, pytest.approx (Study Guide ch. 3 "Testing")
# DEPENDS ON:  src/frugalia/core/k8s_client.py
# USED BY:     make test / CI
# FUNCTIONS:
#   test_parse_cpu / test_parse_mem   "250m"->0.25, "1"->1.0, "512Mi", "1G", None->0.0.
#   test_fmt_cpu                      0.144->"150m", 0.15->"150m", 0->"10m", 1->"1000m".
#   test_fmt_mem                      234Mi->"256Mi", 64Mi->"64Mi", 0->"64Mi", 65Mi->"128Mi".
#   test_round_trip                   parse_cpu(fmt_cpu(x)) >= x for several x.
#     EDGE:  importing k8s_client runs load_kube(), which only logs a warning without a cluster.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_quantities.py
#   uv run pytest tests/unit/test_quantities.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for quantity parsing and formatting."""
#
# import pytest
#
# from frugalia.core.k8s_client import fmt_cpu, fmt_mem, parse_cpu, parse_mem
#
# MI = 1024 * 1024
#
#
# @pytest.mark.parametrize("text, cores", [("250m", 0.25), ("1", 1.0), ("1500m", 1.5), (None, 0.0), ("", 0.0)])
# def test_parse_cpu(text, cores):
#     assert parse_cpu(text) == pytest.approx(cores)
#
#
# @pytest.mark.parametrize("text, n_bytes", [("512Mi", 512 * MI), ("1G", 1e9), ("1Gi", 1024 * MI), (None, 0.0)])
# def test_parse_mem(text, n_bytes):
#     assert parse_mem(text) == pytest.approx(n_bytes)
#
#
# @pytest.mark.parametrize("cores, text", [(0.144, "150m"), (0.15, "150m"), (0.0, "10m"), (1.0, "1000m"), (0.001, "10m")])
# def test_fmt_cpu(cores, text):
#     assert fmt_cpu(cores) == text
#
#
# @pytest.mark.parametrize("n_bytes, text", [(234 * MI, "256Mi"), (64 * MI, "64Mi"), (0, "64Mi"), (65 * MI, "128Mi")])
# def test_fmt_mem(n_bytes, text):
#     assert fmt_mem(n_bytes) == text
#
#
# @pytest.mark.parametrize("cores", [0.01, 0.123, 0.5, 2.345])
# def test_round_trip_never_rounds_down(cores):
#     assert parse_cpu(fmt_cpu(cores)) >= cores
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Comparing floats with ==: use pytest.approx for parsed values.
# - Forgetting the 0.15 case: it is the one that catches the float-noise bug.
# =====================================================================
