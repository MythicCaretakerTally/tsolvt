# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Persist and compare immutable UTC market snapshots."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def save_snapshot(snapshot: dict[str, Any], directory: str | Path = "data/snapshots") -> Path:
    data={**snapshot, "timestamp_utc": snapshot.get("timestamp_utc", datetime.now(UTC).isoformat())}; stamp=data["timestamp_utc"].replace(":","-").replace("+00:00","Z"); path=Path(directory)/f"{stamp}.json"; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(data,indent=2,default=str)); return path

def load_latest(directory: str | Path = "data/snapshots") -> dict[str,Any] | None:
    files=sorted(Path(directory).glob("*.json")); return json.loads(files[-1].read_text()) if files else None

def compare_snapshots(old: dict[str,Any], new: dict[str,Any]) -> dict[str,Any]:
    old_rows={(float(r["strike"]),str(r.get("expiry"))):r for r in old.get("rows",[])}; new_rows={(float(r["strike"]),str(r.get("expiry"))):r for r in new.get("rows",[])}
    common=old_rows.keys() & new_rows.keys(); old_gex=sum(float(r.get("net_gex",0)) for r in old_rows.values()); new_gex=sum(float(r.get("net_gex",0)) for r in new_rows.values()); old_oi=sum(float(r.get("oi",r.get("call_oi",0)+r.get("put_oi",0))) for r in old_rows.values()); new_oi=sum(float(r.get("oi",r.get("call_oi",0)+r.get("put_oi",0))) for r in new_rows.values())
    added = new_rows.keys() - old_rows.keys(); removed = old_rows.keys() - new_rows.keys()
    return {"delta_net_gex":new_gex-old_gex,"delta_oi":new_oi-old_oi,"new_strikes":sorted({k[0] for k in added}),"removed_strikes":sorted({k[0] for k in removed}),"changed_rows":len([k for k in common if new_rows[k] != old_rows[k]]),"support_stability":len(set(old.get("levels",{}).get("supports",[])) & set(new.get("levels",{}).get("supports",[])))}
