"""Command line entry points for snapshots, comparison and HTML reports."""
from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:
    from .charts import (
        export_csv,
        export_html,
        export_json,
        export_monitor_html,
        export_png,
        gex_chart,
        oi_chart,
    )
    from .deribit_client import DeribitAPIError, DeribitClient
    from .gex import calculate_gex
    from .levels import profile_levels
    from .options import filter_expiry, parse_instrument
    from .snapshots import compare_snapshots, load_latest, save_snapshot
except ImportError:
    from charts import (  # type: ignore[no-redef]
        export_csv,
        export_html,
        export_json,
        export_monitor_html,
        export_png,
        gex_chart,
        oi_chart,
    )
    from deribit_client import DeribitAPIError, DeribitClient  # type: ignore[no-redef]
    from gex import calculate_gex  # type: ignore[no-redef]
    from levels import profile_levels  # type: ignore[no-redef]
    from options import filter_expiry, parse_instrument  # type: ignore[no-redef]
    from snapshots import compare_snapshots, load_latest, save_snapshot  # type: ignore[no-redef]

def collect(client: DeribitClient, currency: str, expiry: str, min_notional: float) -> tuple[float,list[dict[str,Any]],dict[str,Any]]:
    ticker=client.get("public/ticker", {"instrument_name":f"{currency}-PERPETUAL"}); spot=float(ticker.get("mark_price") or ticker.get("index_price")); instruments=client.get("public/get_instruments", {"currency":currency,"kind":"option"}); summaries=client.get("public/get_book_summary_by_currency", {"currency":currency,"kind":"option"}); by_name={x.get("instrument_name"):x for x in summaries}; candidates=[]
    for raw in instruments:
        if not raw.get("is_active",True): continue
        try: item=parse_instrument(raw)
        except ValueError: continue
        summary=by_name.get(item["instrument_name"],{}); oi_value=float(summary.get("open_interest") or 0);
        if oi_value*spot < min_notional: continue
        item.update({"oi":oi_value,"notional_usd":oi_value*spot}); candidates.append(item)
    candidates=filter_expiry(candidates,expiry); rows=[]
    for item in candidates:
        tick=client.get("public/ticker",{"instrument_name":item["instrument_name"]}); greeks=tick.get("greeks") or {}; item.update({"gamma":greeks.get("gamma"),"delta":greeks.get("delta"),"vanna":greeks.get("vanna"),"charm":greeks.get("charm")}); rows.append(item)
    computed=calculate_gex(rows,spot); output=[]
    for row in computed:
        output.append({"strike":row.strike,"expiry":row.expiry,"call_oi":row.call_oi,"put_oi":row.put_oi,"gamma":row.gamma,"gex_long":row.gex_long,"gex_short":row.gex_short,"net_gex":row.net_gex,"delta":row.delta,"dex":row.dex,"vanna":row.vanna,"charm":row.charm})
    strikes=[r["strike"] for r in output]; oi_profile=[r["call_oi"]+r["put_oi"] for r in output]; gex=[r["net_gex"] for r in output]; return spot,output,profile_levels(strikes,oi_profile,gex,spot)

def snapshot(args: argparse.Namespace) -> None:
    spot,rows,levels=collect(DeribitClient(),args.currency,args.expiry,args.min_notional); data={"timestamp_utc":datetime.now(UTC).isoformat(),"spot":spot,"parameters":vars(args),"rows":rows,"levels":levels}; path=save_snapshot(data,args.snapshot_dir); figures={"oi":oi_chart(rows,spot,levels),"gex":gex_chart(rows,spot,levels)}; html=export_monitor_html(args.html) if Path(args.html).name == "monitor.html" else export_html(figures,{"spot":spot,"timestamp_utc":data["timestamp_utc"],"levels":levels},args.html,getattr(args,"refresh_seconds",None)); export_json(data,args.json); export_csv(rows,args.csv); 
    try: export_png(figures["gex"],args.png)
    except RuntimeError: pass
    print(json.dumps({"snapshot":str(path),"html":str(html),"json":str(args.json),"csv":str(args.csv),"png":str(args.png),"rows":len(rows)},indent=2))

def monitor(args: argparse.Namespace) -> None:
    if args.interval < 5:
        raise ValueError("--interval deve ser de pelo menos 5 segundos")
    args.refresh_seconds = args.interval
    print(f"Monitor ativo: atualizando {args.html} a cada {args.interval}s. Ctrl-C para sair.")
    try:
        while True:
            try:
                snapshot(args)
            except (DeribitAPIError, OSError, RuntimeError, ValueError) as exc:
                print(f"Falha na atualização: {exc}")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Monitor interrompido.")


def main() -> None:
    parser=argparse.ArgumentParser(prog="gex-btc"); sub=parser.add_subparsers(dest="command",required=True); p=sub.add_parser("snapshot"); p.add_argument("--currency",default="BTC"); p.add_argument("--expiry",choices=["d0","d1","week","all"],default="all"); p.add_argument("--min-notional",type=float,default=1_000_000); p.add_argument("--snapshot-dir",default="data/snapshots"); p.add_argument("--html",default="data/gex_report.html"); p.add_argument("--json",default="data/gex_rows.json"); p.add_argument("--csv",default="data/gex_rows.csv"); p.add_argument("--png",default="data/gex.png"); p.add_argument("--refresh-seconds",type=int,default=0); p.set_defaults(func=snapshot); c=sub.add_parser("compare"); c.add_argument("--snapshot-dir",default="data/snapshots"); c.set_defaults(func=lambda a: print(json.dumps(compare_snapshots(load_latest(a.snapshot_dir) or {}, load_latest(a.snapshot_dir) or {}),indent=2))); m=sub.add_parser("monitor"); m.add_argument("--currency",default="BTC"); m.add_argument("--expiry",choices=["d0","d1","week","all"],default="d1"); m.add_argument("--min-notional",type=float,default=100_000); m.add_argument("--interval",type=int,default=60); m.add_argument("--snapshot-dir",default="data/snapshots"); m.add_argument("--html",default="data/monitor.html"); m.add_argument("--json",default="data/monitor.json"); m.add_argument("--csv",default="data/monitor.csv"); m.add_argument("--png",default="data/monitor.png"); m.set_defaults(func=monitor); s=sub.add_parser("serve", help="Inicia o backend FastAPI e o monitor"); s.add_argument("--host",default="127.0.0.1"); s.add_argument("--port",type=int,default=8000); s.add_argument("--interval",type=int,default=15); s.set_defaults(func=lambda a: __import__("uvicorn").run("src.server:app",host=a.host,port=a.port,reload=False)); args=parser.parse_args(); args.func(args)

if __name__ == "__main__": main()
