import json
import math
import urllib.request
from pathlib import Path
from datetime import datetime, timezone
from strategies import signals
from backtest import daily_signal, candles as fetch_daily_candles

ROOT = Path(__file__).resolve().parent
cfg = json.loads((ROOT / "config.json").read_text())
path = ROOT / "data" / "state.json"

def run():
    assert cfg["paper_only"] is True
    with urllib.request.urlopen("https://api.kraken.com/0/public/OHLC?pair=XBTEUR&interval=15", timeout=30) as response:
        payload = json.load(response)
    if payload["error"]:
        raise RuntimeError(payload["error"])
    candles = next(v for k,v in payload["result"].items() if k != "last")
    closed = candles[:-1]
    if len(closed) < 50:
        raise RuntimeError("Insufficient candles")
    stamp = int(closed[-1][0])
    price = float(closed[-1][4])
    if not __import__('math').isfinite(price) or price <= 0:
        raise RuntimeError("Invalid price")
    now = datetime.now(timezone.utc).timestamp()
    if not 0 <= now - (stamp + 900) <= 1800:
        raise RuntimeError("Stale or future candle")
    initial = cfg["initial_eur"]
    state = json.loads(path.read_text()) if path.exists() else {
        "started": stamp, "last": 0, "portfolios": {
            name: {"cash": initial, "btc": 0, "fees": 0, "halted": False, "trades": []}
            for name in cfg["strategies"]}}
    if stamp <= state["last"]:
        print("No new closed candle")
        return
    if state["last"] and stamp - state["last"] > 900:
        state.setdefault("gaps", []).append({"from": state["last"], "to": stamp, "missing": (stamp-state["last"])//900-1})
    # Execute at a quote observed after the signal, never at the historical close.
    with urllib.request.urlopen("https://api.kraken.com/0/public/Ticker?pair=XBTEUR", timeout=30) as response:
        ticker = json.load(response)
    if ticker["error"]:
        raise RuntimeError(ticker["error"])
    price = float(next(iter(ticker["result"].values()))["c"][0])
    if not __import__("math").isfinite(price) or price <= 0:
        raise RuntimeError("Invalid execution quote")
    if stamp - state["started"] >= cfg["trial_days"] * 86400:
        print("Trial complete")
        return
    fee = cfg["fee_fraction"]
    slip = cfg["slippage_fraction"]
    daily = fetch_daily_candles(1440)
    if not 0 <= now - (daily[-1][0]+86400) < 86400:
        raise RuntimeError("Stale daily candle")
    state["portfolios"].setdefault("daily", {"cash":initial,"btc":0,"fees":0,"halted":False,"trades":[],"started":stamp})
    daily_new = daily[-1][0] != state.get("daily_last")
    closes = [float(c[4]) for c in closed]
    if any(not math.isfinite(c) or c <= 0 for c in closes):
        raise RuntimeError("Invalid signal close")
    intraday = signals(closes)
    trend_spread_pct = 100 * ((sum(closes[-10:]) / 10) / (sum(closes[-50:]) / 50) - 1)
    daily_action = daily_signal([c[2] for c in daily])
    for name, p in state["portfolios"].items():
        signal = (daily_action if daily_new else "wait") if name == "daily" else intraday[name]
        equity = p["cash"] + p["btc"] * price
        peak = max(p.get("peak_equity", initial), equity)
        p["peak_equity"] = peak
        if name != "hold" and equity <= max(initial, peak) * (1-cfg["halt_loss_fraction"]):
            p["halted"] = True
        if p["halted"]:
            signal = "sell"
        if signal == "buy" and not p["btc"] and p["cash"] > 1:
            spend = p["cash"] if name == "hold" else min(p["cash"], cfg["max_buy_eur"])
            qty = spend / (1+fee) / (price*(1+slip))
            cost_fee = spend * fee / (1+fee)
            p["cash"] -= spend
            p["btc"] += qty
            p["fees"] += cost_fee
            p["trades"].append({"time":stamp,"side":"buy","btc":qty,"price":price*(1+slip),"fee":cost_fee})
        elif signal == "sell" and p["btc"] and name != "hold":
            qty = p["btc"]
            gross = qty * price * (1-slip)
            p["cash"] += gross*(1-fee)
            p["fees"] += gross*fee
            p["btc"] = 0
            p["trades"].append({"time":stamp,"side":"sell","btc":qty,"price":price*(1-slip),"fee":gross*fee})
        p["equity"] = round(p["cash"] + p["btc"]*price, 2)
        p["return_pct"] = round((p["equity"]/initial-1)*100, 3)
        p["peak_equity"] = max(p.get("peak_equity", initial), p["equity"])
        p["max_drawdown_pct"] = max(p.get("max_drawdown_pct", 0), 100*(1-p["equity"]/p["peak_equity"]))
    state.setdefault("history", []).append({"time":stamp,"price":price,"equity":{n:p["equity"] for n,p in state["portfolios"].items()}})
    # Research-only data: signal and quote, not additional portfolio capital.
    state.setdefault("observations", []).append({
        "time": stamp, "observed_at": datetime.now(timezone.utc).isoformat(),
        "price": price, "trend_spread_pct": trend_spread_pct,
        "signals": intraday, "daily_signal": daily_action,
        "daily_new": daily_new,
    })
    state["daily_last"] = daily[-1][0]
    state.update(last=stamp, price=price, updated=datetime.now(timezone.utc).isoformat())
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2)+"\n")
    tmp.replace(path)
    print(json.dumps({n:p["equity"] for n,p in state["portfolios"].items()}))

if __name__ == "__main__":
    run()
