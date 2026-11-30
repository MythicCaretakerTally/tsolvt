# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Option instrument normalization and UTC expiry filtering."""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

_NAME = re.compile(r"^BTC-(\d{1,2})([A-Z]{3})(\d{2})-(\d+(?:\.\d+)?)-([CP])$")
_MONTHS = {name: index for index, name in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"), 1)}


def expiration_datetime_utc(instrument: dict[str, Any]) -> datetime | None:
    value = instrument.get("expiration_timestamp")
    if value is not None:
        try: return datetime.fromtimestamp(float(value) / 1000, UTC)
        except (TypeError, ValueError, OSError): pass
    match = _NAME.match(str(instrument.get("instrument_name", "")))
    if not match: return None
    day, month, year = match.groups()[:3]
    try: return datetime(int("20" + year), _MONTHS[month], int(day), tzinfo=UTC)
    except (KeyError, ValueError): return None


def parse_instrument(instrument: dict[str, Any]) -> dict[str, Any]:
    name = str(instrument.get("instrument_name", ""))
    match = _NAME.match(name)
    if not match: raise ValueError(f"Instrumento inválido: {name}")
    expiration = expiration_datetime_utc(instrument)
    if expiration is None: raise ValueError(f"Vencimento inválido: {name}")
    strike = instrument.get("strike") or match.group(4)
    return {"instrument_name": name, "strike": float(strike), "type": "C" if (instrument.get("option_type") or match.group(5).replace("C", "call").replace("P", "put")) in ("C", "call") else "P", "expiry": expiration.isoformat(), "expiration": expiration}


def calendar_days_to_expiration(expiration: datetime, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    if expiration.tzinfo is None or now.tzinfo is None: raise ValueError("datetime deve ser timezone-aware")
    return (expiration.astimezone(UTC).date() - now.astimezone(UTC).date()).days


def filter_expiry(rows: Iterable[dict[str, Any]], expiry: str = "all", now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or datetime.now(UTC); result=[]
    for row in rows:
        expiration = row.get("expiration") or expiration_datetime_utc(row)
        if expiration is None: continue
        days = calendar_days_to_expiration(expiration, now)
        if expiry in ("all", "todos") or (expiry == "d0" and days == 0) or (expiry == "d1" and days == 1) or (expiry == "week" and 0 <= days <= 7):
            result.append({**row, "expiration": expiration, "days": days})
    return result
