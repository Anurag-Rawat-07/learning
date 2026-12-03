# =====================================================================
# FILE:        tests/unit/test_pricing.py
# PURPOSE:     Pins the cost formula to the worked example in src/frugalia/core/pricing.py so
#              any change to the math or the prices is caught immediately.
# SRS:         FR-CE-1, FR-CE-2, NFR-ACC-1
# MILESTONE:   M3
# LEARN FIRST: why pinning exact numbers is useful for money code (Study Guide ch. 3)
# DEPENDS ON:  src/frugalia/core/pricing.py, tests/conftest.py fake_settings (lab prices)
# USED BY:     make test / CI
# FUNCTIONS:
#   test_worked_example      monthly_cost(1 core, 1 GB, replicas=2) == 52.34.
#   test_spot_cheaper        spot 11.02 < on-demand 52.34.
#   test_pvc_and_lb          pvc_monthly_cost("5Gi") == 0.21; lb_monthly_cost() == 18.25.
#   test_zero_replicas       replicas=0 -> 0.0.
#   test_real_file_matches   config/pricing.yaml (once activated) equals the lab prices.
#     EDGE:  the last test skips while config/pricing.yaml is still commented out.
# HOW TO ACTIVATE:
#   uv run python scripts/uncomment_reference.py tests/unit/test_pricing.py
#   uv run pytest tests/unit/test_pricing.py -q
# =====================================================================

# ===== REFERENCE IMPLEMENTATION START =====
# """Tests for frugalia.core.pricing."""
#
# import pytest
# import yaml
#
# from frugalia.core.pricing import lb_monthly_cost, monthly_cost, pvc_monthly_cost
# from tests.conftest import LAB_PRICES, ROOT
#
#
# def test_worked_example(fake_settings):
#     # # (1 * 0.031611 + 1 * 0.004237) * 730 * 2 = 52.33808 -> 52.34
#     assert monthly_cost(1.0, 1e9, replicas=2) == 52.34
#
#
# def test_spot_cheaper(fake_settings):
#     spot = monthly_cost(1.0, 1e9, replicas=2, spot=True)
#     assert spot == 11.02
#     assert spot < monthly_cost(1.0, 1e9, replicas=2)
#
#
# def test_pvc_and_lb(fake_settings):
#     assert pvc_monthly_cost("5Gi") == 0.21
#     assert lb_monthly_cost() == 18.25
#
#
# def test_zero_replicas(fake_settings):
#     assert monthly_cost(1.0, 1e9, replicas=0) == 0.0
#
#
# def test_real_file_matches_lab_prices():
#     data = yaml.safe_load((ROOT / "config" / "pricing.yaml").read_text())
#     if not data:
#         pytest.skip("config/pricing.yaml not activated yet")
#     assert data == LAB_PRICES
# ===== REFERENCE IMPLEMENTATION END =====

# =====================================================================
# COMMON MISTAKES
# - Using approx for money: these are rounded to cents, compare exactly.
# - Updating the expected number to make a failing test pass without checking WHY it changed.
# =====================================================================
