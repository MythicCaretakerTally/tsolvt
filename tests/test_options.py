from datetime import UTC, datetime

from options import calendar_days_to_expiration, expiration_datetime_utc, parse_instrument


def test_parse_instrument_and_expiration_utc():
    item = {"instrument_name": "BTC-7AUG26-100000-C", "expiration_timestamp": 1786089600000}
    parsed = parse_instrument(item)
    assert parsed["strike"] == 100000.0
    assert parsed["type"] == "C"
    expiration = expiration_datetime_utc(item)
    assert expiration.tzinfo == UTC


def test_d0_d1_uses_utc_calendar_dates():
    now = datetime(2026, 8, 7, 23, 59, tzinfo=UTC)
    tomorrow = datetime(2026, 8, 8, 0, 1, tzinfo=UTC)
    assert calendar_days_to_expiration(tomorrow, now) == 1
