from __future__ import annotations

from datetime import UTC, datetime

import pytest

from greeks import (
    CHEX_UNIT,
    VOL_POINT,
    GreekConfig,
    black_scholes_greeks,
    calculate_charm_position_1day,
    calculate_chex_usd_1day,
    calculate_raw_charm_1day,
    calculate_vex_1vol,
    calculate_vex_usd_1vol,
    enrich_greek_exposures,
)
from normalization import normalize_option


def test_estimated_vanna_matches_centered_delta_difference() -> None:
    config = GreekConfig(risk_free_rate=0.02, dividend_yield=0.0)
    args = (100.0, 105.0, 0.5, 0.25, "C", config)
    analytical = black_scholes_greeks(*args)
    epsilon = 1e-5
    plus = black_scholes_greeks(100.0, 105.0, 0.5, 0.25 + epsilon, "C", config)
    minus = black_scholes_greeks(100.0, 105.0, 0.5, 0.25 - epsilon, "C", config)
    finite_difference = (plus["delta"] - minus["delta"]) / (2.0 * epsilon)
    assert analytical["vanna"] == pytest.approx(finite_difference, rel=1e-5, abs=1e-7)


def test_vanna_exposure_uses_normalized_oi_and_preserves_explicit_unit() -> None:
    row = normalize_option(
        "ALPACA", "SPX-2030-01-01-100-C", "SPX", "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=7.0, oi_unit="contracts",
        contract_multiplier=100.0, iv=0.25,
    )
    enriched = enrich_greek_exposures(
        [row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["oi_normalized"] == 700.0
    assert enriched["vanna_source"] == "estimated"
    assert enriched["vanna_exposure"] == pytest.approx(enriched["vanna"] * 700.0)
    assert enriched["vanna_exposure_unit"] == "OI*DELTA_PER_VOL"


def test_current_vanna_exposure_is_not_labeled_as_usd_vex() -> None:
    row = normalize_option(
        "DERIBIT", "BTC-2030-01-01-100-C", "BTC", "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=2.0, oi_unit="BTC",
        contract_multiplier=1.0, iv=0.25,
    )
    enriched = enrich_greek_exposures(
        [row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["vanna_exposure_unit"] == "OI*DELTA_PER_VOL"
    assert "USD" not in str(enriched["vanna_exposure_unit"])


def test_native_vanna_keeps_native_provenance_and_uses_normalized_oi() -> None:
    row = normalize_option(
        "DERIBIT", "BTC-2030-01-01-100-P", "BTC", "2030-01-01T00:00:00+00:00",
        100.0, "P", spot=100.0, open_interest=3.0, oi_unit="BTC",
        contract_multiplier=1.0, iv=0.25, vanna=0.125,
    )
    enriched = enrich_greek_exposures(
        [row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["vanna_source"] == "native"
    assert enriched["vanna_exposure"] == pytest.approx(0.375)


def test_vex_uses_one_vol_point_and_does_not_double_count_multiplier() -> None:
    assert VOL_POINT == 0.01
    assert calculate_vex_1vol(2.0, 700.0) == pytest.approx(14.0)
    assert calculate_vex_usd_1vol(2.0, 700.0, 100.0) == pytest.approx(1400.0)
    # The position input is already normalized to 7 contracts * 100 units.
    assert calculate_vex_1vol(2.0, 700.0) != pytest.approx(1400.0)


def test_enriched_vex_uses_estimated_vanna_even_when_native_is_present() -> None:
    row = normalize_option(
        "ALPACA", "SPX-2030-01-01-100-C", "SPX", "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=7.0, oi_unit="contracts",
        contract_multiplier=100.0, iv=0.25, vanna=999.0,
    )
    enriched = enrich_greek_exposures(
        [row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["vanna_source"] == "native"
    assert enriched["vex_source"] == "estimated"
    estimated = black_scholes_greeks(100.0, 100.0, 1.0, 0.25, "C")["vanna"]
    assert enriched["vex_1vol"] == pytest.approx(estimated * 0.01 * 700.0)
    assert enriched["vex_usd_1vol"] == pytest.approx(enriched["vex_1vol"] * 100.0)


def test_vex_missing_required_inputs_is_unavailable_not_zero() -> None:
    row = normalize_option(
        "DERIBIT", "BTC-2030-01-01-100-C", "BTC", "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=2.0, oi_unit="BTC",
        contract_multiplier=1.0,
    )
    enriched = enrich_greek_exposures(
        [row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["vex_1vol"] is None
    assert enriched["vex_usd_1vol"] is None
    assert enriched["vex_source"] == "unavailable"


def test_chex_canonical_layer_scales_charm_once_and_preserves_legacy_charm() -> None:
    row = normalize_option(
        "ALPACA", "SPX-2030-01-01-100-C", "SPX", "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=7.0, oi_unit="contracts",
        contract_multiplier=100.0, iv=0.25,
    )
    enriched = enrich_greek_exposures([row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC))[0]
    raw = calculate_raw_charm_1day(100.0, 100.0, 1.0, 0.25, "C")
    position = calculate_charm_position_1day(raw, 700.0)
    chex = calculate_chex_usd_1day(position, 100.0)
    assert enriched["charm_exposure"] == pytest.approx(position)
    assert enriched["raw_charm_1day"] == pytest.approx(raw)
    assert enriched["charm_position_1day"] == pytest.approx(position)
    assert enriched["chex_usd_1day"] == pytest.approx(chex)
    assert enriched["chex_unit"] == CHEX_UNIT


def test_chex_one_day_finite_difference_uses_decreasing_tte() -> None:
    raw = calculate_raw_charm_1day(100.0, 100.0, 1.0, 0.25, "C")
    delta_now = black_scholes_greeks(100.0, 100.0, 1.0, 0.25, "C")["delta"]
    delta_next_day = black_scholes_greeks(100.0, 100.0, 1.0 - 1.0 / 365.0, 0.25, "C")["delta"]
    assert delta_next_day - delta_now == pytest.approx(raw, rel=1e-3, abs=1e-8)


@pytest.mark.parametrize("spot", [0.0, -1.0, None])
def test_chex_invalid_spot_is_unavailable(spot: float | None) -> None:
    assert calculate_chex_usd_1day(1.0, spot) is None


def test_chex_scaling_is_linear_and_multiplier_is_not_reapplied() -> None:
    base = calculate_chex_usd_1day(calculate_charm_position_1day(2.0, 700.0), 100.0)
    doubled_position = calculate_chex_usd_1day(calculate_charm_position_1day(2.0, 1400.0), 100.0)
    doubled_spot = calculate_chex_usd_1day(calculate_charm_position_1day(2.0, 700.0), 200.0)
    assert base == pytest.approx(140000.0)
    assert doubled_position == pytest.approx(base * 2.0)
    assert doubled_spot == pytest.approx(base * 2.0)


@pytest.mark.parametrize(
    ("source", "asset", "oi", "oi_unit", "multiplier"),
    [("DERIBIT", "BTC", 2.0, "BTC", 1.0), ("ALPACA", "SPX", 7.0, "contracts", 100.0)],
)
def test_chex_cross_source_unit_is_canonical(
    source: str, asset: str, oi: float, oi_unit: str, multiplier: float,
) -> None:
    row = normalize_option(
        source, f"{asset}-2030-01-01-100-C", asset, "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=100.0, open_interest=oi, oi_unit=oi_unit,
        contract_multiplier=multiplier, iv=0.25,
    )
    enriched = enrich_greek_exposures([row], 100.0, now=datetime(2029, 1, 1, tzinfo=UTC))[0]
    assert enriched["chex_usd_1day"] is not None
    assert enriched["chex_unit"] == CHEX_UNIT


@pytest.mark.parametrize(
    ("source", "asset", "spot", "oi", "oi_unit", "multiplier"),
    [
        ("DERIBIT", "ETH", 200.0, 5.0, "ETH", 1.0),
        ("ALPACA", "NASDAQ", 720.0, 12.0, "contracts", 100.0),
    ],
)
def test_vex_fixture_units_are_comparable_after_normalization(
    source: str, asset: str, spot: float, oi: float, oi_unit: str, multiplier: float,
) -> None:
    underlying = "NDX" if asset == "NASDAQ" else asset
    row = normalize_option(
        source, f"{asset}-2030-01-01-100-C", underlying, "2030-01-01T00:00:00+00:00",
        100.0, "C", spot=spot, open_interest=oi, oi_unit=oi_unit,
        contract_multiplier=multiplier, iv=0.25,
    )
    enriched = enrich_greek_exposures(
        [row], spot, now=datetime(2029, 1, 1, tzinfo=UTC),
    )[0]
    assert enriched["oi_normalized"] == pytest.approx(oi * multiplier)
    assert enriched["vex_1vol_unit"] == "UNDERLYING_DELTA_PER_VOL_POINT"
    assert enriched["vex_usd_1vol_unit"] == "USD_DELTA_PER_VOL_POINT"
