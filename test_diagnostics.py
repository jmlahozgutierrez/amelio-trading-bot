import unittest
from diagnostics import audit


class DiagnosticTests(unittest.TestCase):
    def test_crypto_cost_and_cash(self):
        cfg = {"paper_only": True, "fee_fraction": .004, "slippage_fraction": .001,
               "initial_eur": 1000, "interval_minutes": 15}
        trades = [{"side": "buy", "btc": 1., "price": 100.1, "fee": .4},
                  {"side": "sell", "btc": 1., "price": 100.3995, "fee": .4}]
        cash = 1000 - 100.1 - .4 + 100.3995 - .4
        portfolio = {"cash": cash, "btc": 0, "equity": cash, "fees": .8, "trades": trades}
        s = {"started": 0, "last": 1800, "gaps": [{"missing": 1}],
             "portfolios": {"trend": portfolio, "hold": {"cash": 1000, "btc": 0, "equity": 1000, "fees": 0, "trades": []}}}
        report = audit(s,cfg)
        p = report["portfolios"]["trend"]
        self.assertAlmostEqual(p["pnl_before_observed_costs_eur"], .5)
        self.assertEqual(p["gross_wins_erased_by_costs"], 1)
        self.assertEqual(p["net_wins"], 0)
        self.assertAlmostEqual(report["coverage"]["inferred_coverage_pct"], 200/3)
        self.assertEqual(report["warnings"], [])
        portfolio["cash"] += 1
        self.assertIn("trend: cash reconciliation mismatch", audit(s,cfg)["warnings"])

    def test_stock_cost_and_positions(self):
        cfg = {"mode": "paper_only", "spread_bps": 5, "fx_bps": 15}
        cash = 100 - 50*1.00175 - .5 + 51*.99825 - .5
        p = {"initial": 100, "cash": cash, "equity": cash, "positions": {},
             "trades": [{"side": "buy", "symbol": "TEST", "quantity": 1, "price_eur": 50, "fee": .5},
                        {"side": "sell", "symbol": "TEST", "quantity": 1, "price_eur": 51, "fee": .5}]}
        s = {"started": "test", "last": "test",
             "portfolios": {"trend": p, "hold": {"initial": 100, "equity": 100, "cash": 100, "positions": {}, "trades": []}}}
        result = audit(s,cfg)
        self.assertAlmostEqual(result["portfolios"]["trend"]["pnl_before_observed_costs_eur"], 1)
        self.assertAlmostEqual(result["portfolios"]["trend"]["total_cost_eur"], 1+101*.00175)
        self.assertEqual(result["portfolios"]["trend"]["gross_wins_erased_by_costs"], 1)
        self.assertEqual(result["warnings"], [])

    def test_live_config_rejected(self):
        with self.assertRaises(ValueError):
            audit({}, {"fee_fraction": .004, "paper_only": False})
        with self.assertRaises(ValueError):
            audit({}, {"mode": "real"})
