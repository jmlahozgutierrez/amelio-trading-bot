"""Experimental signals using completed 15-minute candles only."""

def signals(closes):
    if len(closes) < 50:
        return {name: "wait" for name in ("trend", "rebound", "mixed", "hold")}
    fast = sum(closes[-10:]) / 10
    slow = sum(closes[-50:]) / 50
    trend = "buy" if fast > slow else "sell"
    changes = [b-a for a,b in zip(closes[-15:-1], closes[-14:])]
    gain = sum(max(x,0) for x in changes)
    loss = sum(max(-x,0) for x in changes)
    rsi = 100 * gain / (gain + loss) if gain + loss else 50
    rebound = "buy" if rsi < 30 and closes[-1] > closes[-2] else "sell" if rsi > 65 else "wait"
    mixed = "buy" if trend == "buy" and rebound == "buy" else "sell" if trend == "sell" or rebound == "sell" else "wait"
    return dict(trend=trend, rebound=rebound, mixed=mixed, hold="buy")
