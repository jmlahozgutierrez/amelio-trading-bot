import unittest
from strategies import signals

class StrategyTests(unittest.TestCase):
    def test_warmup(self):
        self.assertEqual(set(signals([100]*49).values()), {"wait"})
    def test_rising(self):
        self.assertEqual(signals(list(range(1, 61)))["trend"], "buy")
    def test_falling(self):
        self.assertEqual(signals(list(range(60, 0, -1)))["trend"], "sell")
    def test_hold(self):
        self.assertEqual(signals([100]*60)["hold"], "buy")
    def test_flat(self):
        self.assertEqual(signals([100]*60)["rebound"], "wait")

if __name__ == "__main__":
    unittest.main()
