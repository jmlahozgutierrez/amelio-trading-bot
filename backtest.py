"""Paper-only daily SMA and historical comparison. No orders."""
import json
import math
import urllib.request
from strategies import signals

def daily_signal(closes):
    if len(closes) < 50:
        return "wait"
    return "buy" if sum(closes[-20:])/20 > sum(closes[-50:])/50 else "sell"

def candles(interval):
    with urllib.request.urlopen(f"https://api.kraken.com/0/public/OHLC?pair=XBTEUR&interval={interval}", timeout=30) as r:
        data = json.load(r)
    if data["error"]:
        raise RuntimeError(data["error"])
    rows = next(v for k,v in data["result"].items() if k != "last")[:-1]
    result = [(int(v[0]), float(v[1]), float(v[4])) for v in rows]
    if len(result) < 51 or any(not math.isfinite(x) or x <= 0 for row in result for x in row[1:]):
        raise ValueError("Invalid history")
    if any(b[0]-a[0] != interval*60 for a,b in zip(result,result[1:])):
        raise ValueError("History contains gaps")
    return result

def simulate(rows, name, signal, allocation, fee=.004, slip=.001):
    cash, btc, peak, dd, trades, fees = 1000., 0., 1000., 0., 0, 0.
    halted = False
    closes = [r[2] for r in rows]
    for i in range(50,len(rows)):
        price = rows[i][1]
        equity = cash + btc*price
        peak = max(peak,equity)
        if name != "hold" and equity <= max(950,peak*.95):
            halted = True
        action = "sell" if halted else signal(closes[:i])
        if action == "buy" and not btc and cash > 1:
            spend = min(cash,allocation)
            fees += spend*fee/(1+fee)
            btc = spend/(1+fee)/(price*(1+slip))
            cash -= spend
            trades += 1
        elif action == "sell" and btc:
            gross = btc*price*(1-slip)
            fees += gross*fee
            cash += gross*(1-fee)
            btc = 0.
            trades += 1
        for mark in (price,rows[i][2]):
            equity = cash+btc*mark
            peak = max(peak,equity)
            dd = max(dd,1-equity/peak)
    return dict(equity=round(equity,2),return_pct=round((equity/1000-1)*100,3),max_drawdown_pct=round(dd*100,3),trades=trades,fees=round(fees,2),halted=halted)

def main():
    report = {}
    for interval,names in [(15,["trend","rebound","mixed","hold"]),(1440,["daily","hold"])]:
        rows = candles(interval)
        results = {}
        for name in names:
            fn = daily_signal if name == "daily" else lambda c,n=name: signals(c)[n]
            results[name] = simulate(rows,name,fn,1000 if name=="hold" else 250)
        report[str(interval)] = dict(start=rows[50][0],end=rows[-1][0],bars=len(rows)-50,results=results)
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
