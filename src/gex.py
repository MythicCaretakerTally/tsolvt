"""GEX/DEX calculations with explicit unit and sign conventions.

Deribit option gamma is quoted per BTC per USD^2; open interest is in BTC,
spot is USD/BTC. Therefore gamma * OI * spot^2 * move is USD for that move.
Deribit Greeks are used as supplied; missing Greeks are never fabricated.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

SCENARIOS = (0.005, 0.01, 0.02, 0.05)

@dataclass(frozen=True)
class GexConvention:
    call_sign: int = 1
    put_sign: int = -1

@dataclass(frozen=True)
class GexRow:
    strike: float; expiry: str; call_oi: float; put_oi: float; gamma: float; gex_long: float; gex_short: float; net_gex: float; delta: float | None; dex: float | None; vanna: float | None; charm: float | None

def _single_gex(gamma: float, open_interest: float, spot: float, move: float) -> float:
    return float(gamma) * float(open_interest) * float(spot) ** 2 * float(move)

def scenario_gex(gamma: float, open_interest: float, spot: float, moves: Iterable[float] = SCENARIOS) -> list[float]:
    return [_single_gex(gamma, open_interest, spot, move) for move in moves]

def calculate_gex(rows: Any = None, spot: float | None = None, convention: GexConvention | None = None, move: float = 0.01, gamma: float | None = None, open_interest: float | None = None) -> Any:
    convention = convention or GexConvention()
    if gamma is not None:
        if open_interest is None or spot is None:
            raise ValueError("open_interest e spot são obrigatórios")
        return _single_gex(gamma, open_interest, spot, move)
    if isinstance(rows, (int, float)):
        if spot is None: raise ValueError("spot é obrigatório")
        raise TypeError("use gamma= e open_interest= para calcular um contrato")
    if spot is None: raise ValueError("spot é obrigatório")
    grouped: dict[tuple[float, str], dict[str, Any]] = {}
    for row in rows:
        gamma = row.get("gamma")
        oi = float(row.get("oi", row.get("open_interest", 0)) or 0)
        if gamma is None or oi <= 0: continue
        key=(float(row["strike"]), str(row.get("expiry", "unknown")))
        item=grouped.setdefault(key, {"call_oi":0.0,"put_oi":0.0,"gamma":float(gamma),"delta":row.get("delta"),"vanna":row.get("vanna"),"charm":row.get("charm"),"call_gex":0.0,"put_gex":0.0})
        item["gamma"] = float(gamma); kind=str(row.get("type", row.get("option_type", ""))).upper()
        value=_single_gex(float(gamma), oi, spot, move)
        if kind in ("C", "CALL"): item["call_oi"]+=oi; item["call_gex"]+=value
        else: item["put_oi"]+=oi; item["put_gex"]+=value
    result=[]
    for (strike, expiry), item in sorted(grouped.items()):
        long_gex=item["call_gex"] if convention.call_sign > 0 else item["put_gex"]
        short_gex=item["put_gex"] if convention.put_sign < 0 else item["call_gex"]
        net=item["call_gex"]*convention.call_sign + item["put_gex"]*convention.put_sign
        delta=item["delta"]; dex=None if delta is None else float(delta)*(item["call_oi"]+item["put_oi"])*spot
        result.append(GexRow(strike, expiry, item["call_oi"], item["put_oi"], item["gamma"], long_gex, short_gex, net, delta, dex, item["vanna"], item["charm"]))
    return result
