import unittest
from research import compare


class ResearchTest(unittest.TestCase):
    def test_buffer_avoids_small_whipsaws(self):
        cfg = dict(paper_only=True, initial_eur=1000, fee_fraction=.004,
                   slippage_fraction=.001, max_buy_eur=250, halt_loss_fraction=.05)
        obs = [{"time": i, "price": 100, "trend_spread_pct": sp,
                "signals": {"trend": "buy" if sp > 0 else "sell"}}
               for i,sp in enumerate([.1,-.1,.1,-.1])]
        rpt = compare({"observations": obs},cfg)
        self.assertEqual(rpt["results"]["trend_reference"]["movements"], 4)
        self.assertEqual(rpt["results"]["trend_buffer_0_25pp"]["movements"], 0)
        self.assertEqual(rpt["results"]["trend_buffer_0_25pp"]["equity_eur"], 1000)
        self.assertLess(rpt["results"]["trend_reference"]["equity_eur"], 1000)
        self.assertEqual(compare({},cfg)["observations"], 0)
