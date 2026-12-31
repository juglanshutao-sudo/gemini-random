import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sketches import P2Quantile, GKSketch, KLLSketch, DDSketch


class TestSketches(unittest.TestCase):
    def test_uniform_accuracy(self):
        rng = np.random.default_rng(42)
        data = rng.uniform(1.0, 100.0, size=5000)
        true_p50 = float(np.quantile(data, 0.5))
        true_p99 = float(np.quantile(data, 0.99))

        p2 = P2Quantile(0.5)
        gk = GKSketch(eps=0.01)
        kll = KLLSketch(k=128, seed=1)
        dd = DDSketch(alpha=0.01)
        for x in data:
            p2.add(x); gk.add(x); kll.add(x); dd.add(x)

        self.assertAlmostEqual(p2.quantile(), true_p50, delta=3.0)
        self.assertAlmostEqual(gk.quantile(0.5), true_p50, delta=2.0)
        self.assertAlmostEqual(kll.quantile(0.5), true_p50, delta=3.0)
        self.assertAlmostEqual(dd.quantile(0.99), true_p99, delta=2.0)

    def test_negative_and_zero_ddsketch(self):
        dd = DDSketch(alpha=0.02)
        for x in [-50.0, -10.0, 0.0, 0.0, 10.0, 50.0]:
            dd.add(x)
        self.assertLess(dd.quantile(0.1), 0.0)
        self.assertGreater(dd.quantile(0.9), 0.0)

    def test_small_streams(self):
        for sk in [GKSketch(0.01), KLLSketch(32, seed=0), DDSketch(0.01)]:
            sk.add(7.5)
            self.assertAlmostEqual(sk.quantile(0.5), 7.5, delta=0.2)


if __name__ == "__main__":
    unittest.main()
