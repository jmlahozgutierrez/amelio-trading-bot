"""Read-only paper-trading accounting. Never fetches quotes or places orders."""
import json
import math
from pathlib import Path


def audit(state, config):
    crypto = "fee_fraction" in config
    if crypto:
        if config.get("paper_only") is not True:
            raise ValueError("Paper-only configuration required")
    elif config.get("mode") != "paper_only":
        raise ValueError("Paper-only configuration required")
    portfolios = {}
    warnings = []
    for name, p in state["portfolios"].items():
        initial = config["initial_eur"] if crypto else p["initial"]
        fees = impact = gross_notional = 0.0
        reconstructed_cash = initial
        positions = {}
        opens = {}
        closed = wins = gross_wins = costs_flip = 0
        realized_net = realized_gross = 0.0
        for t in p["trades"]:
            symbol = "BTC" if crypto else t["symbol"]
            qty = t["btc"] if crypto else t["quantity"]
            fill_price = t["price"] if crypto else t["price_eur"]
            fee = t["fee"]
            side = t["side"]
            if side not in ("buy", "sell") or not all(math.isfinite(x) and x >= 0 for x in (qty, fill_price, fee)) or qty <= 0 or fill_price <= 0:
                raise ValueError(f"{name}: invalid trade")
            # Crypto stores the simulated fill (including slippage);
            # Bolsa stores the unadjusted EUR mark.
            if crypto:
                slip = config["slippage_fraction"]
                mark = fill_price / (1 + slip if side == "buy" else 1 - slip)
                fill = fill_price
            else:
                mark = fill_price
                cost = (config["spread_bps"] / 2 + config["fx_bps"]) / 10000
                fill = mark * (1 + cost if side == "buy" else 1 - cost)
            mark_value = qty * mark
            fill_value = qty * fill
            drag = abs(fill_value - mark_value)
            fees += fee
            impact += drag
            gross_notional += mark_value
            if side == "buy":
                if symbol in opens:
                    warnings.append(f"{name}: repeated buy of {symbol}, round-trip accounting may be incomplete")
                opens[symbol] = (qty, mark_value, fill_value + fee)
                reconstructed_cash -= fill_value + fee
                positions[symbol] = positions.get(symbol, 0) + qty
            else:
                reconstructed_cash += fill_value - fee
                positions[symbol] = positions.get(symbol, 0) - qty
                entry = opens.pop(symbol, None)
                if entry is None or not math.isclose(entry[0], qty, rel_tol=1e-8, abs_tol=1e-10):
                    warnings.append(f"{name}: unmatched exit of {symbol}")
                else:
                    gross = mark_value - entry[1]
                    net = fill_value - fee - entry[2]
                    closed += 1
                    gross_wins += int(gross > 1e-8)
                    wins += int(net > 1e-8)
                    costs_flip += int(gross > 1e-8 and net <= 1e-8)
                    realized_net += net
                    realized_gross += gross
        current_positions = {"BTC": p["btc"]} if crypto else p["positions"]
        for symbol in set(positions) | set(current_positions):
            if not math.isclose(positions.get(symbol, 0), current_positions.get(symbol, 0), rel_tol=1e-8, abs_tol=1e-9):
                warnings.append(f"{name}: position reconciliation mismatch for {symbol}")
        if not math.isclose(reconstructed_cash, p["cash"], abs_tol=0.01):
            warnings.append(f"{name}: cash reconciliation mismatch")
        if crypto and not math.isclose(fees, p["fees"], abs_tol=0.01):
            warnings.append(f"{name}: fee reconciliation mismatch")
        equity = p["equity"]
        net = equity - initial
        # Add back observed costs, not a resimulation with reinvestment.
        portfolios[name] = dict(
            initial_eur=initial, equity_eur=equity,
            net_pnl_eur=net, net_return_pct=100 * net / initial,
            fees_eur=fees, spread_fx_slippage_eur=impact,
            total_cost_eur=fees + impact,
            pnl_before_observed_costs_eur=net + fees + impact,
            turnover_eur=gross_notional,
            movements=len(p["trades"]), closed_round_trips=closed,
            gross_wins=gross_wins, net_wins=wins, gross_wins_erased_by_costs=costs_flip,
            realized_net_eur=realized_net, realized_gross_eur=realized_gross,
            exposure_pct=100 * (equity - p["cash"]) / equity if equity else None,
            drawdown_pct=p.get("max_drawdown_pct"),
            halted=p.get("halted"),
        )
    active = [p for n, p in portfolios.items() if n != "hold"]
    def aggregate(items):
        initial = sum(p["initial_eur"] for p in items)
        equity = sum(p["equity_eur"] for p in items)
        return dict(initial_eur=initial, equity_eur=equity,
                    net_return_pct=100 * (equity / initial - 1),
                    fees_eur=sum(p["fees_eur"] for p in items),
                    total_cost_eur=sum(p["total_cost_eur"] for p in items),
                    pnl_before_observed_costs_eur=sum(p["pnl_before_observed_costs_eur"] for p in items))
    active_total = aggregate(active)
    coverage = None
    if crypto:
        expected = 1 + (state["last"] - state["started"]) // (60 * config["interval_minutes"])
        missing = sum(g["missing"] for g in state.get("gaps", []))
        coverage = dict(expected_intervals=expected, reported_missing_intervals=missing,
                        inferred_coverage_pct=100 * (expected - missing) / expected,
                        retained_history_rows=len(state.get("history", [])),
                        note="Inferred from reported gaps; early rows may not be retained.")
    else:
        observations = state.get("observations", [])
        coverage = dict(observed_since_instrumentation=len(observations),
                        missed_common_bars_since_instrumentation=sum(o.get("skipped_common_bars", 0) for o in observations),
                        note="Only bars present in the common provider index; not a full exchange-calendar coverage measure.")
    return dict(paper_only=True, started=state["started"], last=state["last"],
                updated=state.get("updated"), portfolios=portfolios,
                all_portfolios=aggregate(list(portfolios.values())),
                active=active_total, cash_benchmark_return_pct=0.0,
                hold_return_pct=portfolios["hold"]["net_return_pct"],
                advantage_vs_hold_pp=active_total["net_return_pct"] - portfolios["hold"]["net_return_pct"],
                coverage=coverage, warnings=warnings,
                limitations=["Cost add-back is accounting, not a frictionless counterfactual.",
                             "Marked equity excludes future closing costs and taxes.",
                             "Coverage is inferred from recorded observations, not proof of all expected market bars."])


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(json.dumps(audit(json.loads((root / "data/state.json").read_text()),
                           json.loads((root / "config.json").read_text())), indent=2, allow_nan=False))
