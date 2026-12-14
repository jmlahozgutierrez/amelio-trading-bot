import unittest
from backtest import daily_signal, simulate

class BacktestTests(unittest.TestCase):
    def test_daily(self):
        self.assertEqual(daily_signal([1]*49),"wait")
        self.assertEqual(daily_signal(list(range(1,61))),"buy")
        self.assertEqual(daily_signal(list(range(60,0,-1))),"sell")
    def test_costs(self):
        rows = [(i*900,100.,100.) for i in range(60)]
        result = simulate(rows,"hold",lambda c:"buy",1000)
        self.assertEqual(result["trades"],1)
        self.assertAlmostEqual(result["equity"],995.02,places=2)
    def test_wait(self):
        rows = [(i*900,100.,100.) for i in range(60)]
        self.assertEqual(simulate(rows,"daily",lambda c:"wait",250)["equity"],1000)
