"""Prospective paired research; independent virtual capital, no state writes."""
import json
from pathlib import Path


def compare(state, cfg):
    if cfg.get("paper_only") is not True:
        raise ValueError("Paper-only configuration required")
    observations = state.get("observations", [])
    initial = cfg["initial_eur"]
    fee, slip = cfg["fee_fraction"], cfg["slippage_fraction"]
    result = {}
    for variant in ("trend_reference", "trend_buffer_0_25pp"):
        cash, qty, fees, peak, dd, count = initial, 0., 0., initial, 0., 0
        halted = False
        for obs in observations:
            price = obs["price"]
            spread = obs["trend_spread_pct"]
            equity = cash + qty * price
            peak = max(peak, equity)
            if equity <= max(initial, peak) * (1 - cfg["halt_loss_fraction"]):
                halted = True
            if variant == "trend_reference":
                signal = obs["signals"]["trend"]
            else:
                # Fixed, symmetric buffer; chosen as a hypothesis, not optimized.
                signal = "buy" if spread > .25 else "sell" if spread < -.25 else "wait"
            if halted:
                signal = "sell"
            if signal == "buy" and not qty and cash > 1:
                spend = min(cash, cfg["max_buy_eur"])
                qty = spend / (1 + fee) / (price * (1 + slip))
                fees += spend * fee / (1 + fee)
                cash -= spend
                count += 1
            elif signal == "sell" and qty:
                gross = qty * price * (1 - slip)
                cash += gross * (1 - fee)
                fees += gross * fee
                qty = 0.
                count += 1
            equity = cash + qty * price
            peak = max(peak, equity)
            dd = max(dd, 100 * (1 - equity / peak))
        equity = cash + qty * observations[-1]["price"] if observations else initial
        result[variant] = dict(equity_eur=equity, return_pct=100*(equity / initial - 1),
                               movements=count, fees_eur=fees, max_drawdown_pct=dd, halted=halted)
    return dict(paper_only=True, research_only=True, observations=len(observations),
                first=observations[0]["time"] if observations else None,
                last=observations[-1]["time"] if observations else None,
                results=result, cash_return_pct=0.0,
                notes="Both models start fresh on the same recorded quote; not official portfolio results. This is a fixed exploratory comparison, not a forecast.")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(json.dumps(compare(json.loads((root / "data/state.json").read_text()),
                             json.loads((root / "config.json").read_text())), indent=2, allow_nan=False))
