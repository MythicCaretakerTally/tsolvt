# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
import pytest

from gex import GexConvention, calculate_gex, scenario_gex


def test_gex_units_and_scenarios():
    value = calculate_gex(gamma=0.0002, open_interest=10, spot=50_000, move=0.01)
    assert value == pytest.approx(50_000)
    assert scenario_gex(0.0002, 10, 50_000, [0.005, 0.01, 0.02]) == pytest.approx([25_000, 50_000, 100_000])


def test_signed_convention_is_configurable():
    rows = [{"strike": 50_000, "expiry": "D0", "type": "C", "oi": 10, "gamma": 0.0002}]
    result = calculate_gex(rows, spot=50_000, convention=GexConvention(call_sign=1, put_sign=-1))
    assert result[0].net_gex == pytest.approx(50_000)


def test_missing_gamma_is_not_invented():
    rows = [{"strike": 50_000, "expiry": "D0", "type": "P", "oi": 10, "gamma": None}]
    assert calculate_gex(rows, spot=50_000) == []
