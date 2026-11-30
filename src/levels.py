# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Contiguous profile levels; OI and GEX semantics remain separate."""
from __future__ import annotations

from collections.abc import Iterable

import numpy as np


def contiguous_value_area(strikes: list[float], totals: np.ndarray, percentage: float = 0.70) -> tuple[float, float, float]:
    if not strikes or totals.size != len(strikes) or float(totals.sum()) <= 0: raise ValueError("perfil vazio ou não positivo")
    poc_idx=int(np.argmax(totals)); selected={poc_idx}; accumulated=float(totals[poc_idx]); left=poc_idx-1; right=poc_idx+1; target=float(totals.sum())*percentage
    while accumulated < target and (left >= 0 or right < len(strikes)):
        lv=float(totals[left]) if left >= 0 else -1.0; rv=float(totals[right]) if right < len(strikes) else -1.0
        if rv > lv: selected.add(right); accumulated += max(rv,0.0); right += 1
        else: selected.add(left); accumulated += max(lv,0.0); left -= 1
    values=[strikes[i] for i in selected]; return strikes[poc_idx], min(values), max(values)

def profile_levels(strikes: Iterable[float], oi: Iterable[float], gex: Iterable[float], spot: float) -> dict[str, object]:
    s=sorted({float(x) for x in strikes}); oi_map={float(k):float(v) for k,v in zip(strikes,oi)}; gx_map={float(k):float(v) for k,v in zip(strikes,gex)}
    if not s: return {"oi_poc":None,"gex_poc":None,"value_area":None,"supports":[],"resistances":[],"gamma_walls":[]}
    totals=np.array([oi_map.get(k,0.0) for k in s]); oi_poc,val,vah=contiguous_value_area(s,totals) if totals.sum()>0 else (None,None,None)
    gex_poc=s[int(np.argmax(np.abs([gx_map.get(k,0.0) for k in s])))]
    return {"oi_poc":oi_poc,"gex_poc":gex_poc,"value_area":None if oi_poc is None else (val,vah),"supports":sorted((k for k in s if k < spot), key=lambda k: oi_map.get(k,0), reverse=True)[:5],"resistances":sorted((k for k in s if k > spot), key=lambda k: oi_map.get(k,0), reverse=True)[:5],"gamma_walls":sorted(s,key=lambda k: abs(gx_map.get(k,0)),reverse=True)[:5]}
