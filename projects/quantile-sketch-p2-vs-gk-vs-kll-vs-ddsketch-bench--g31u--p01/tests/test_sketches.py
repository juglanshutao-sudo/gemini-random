import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sketches import DDSketch, GKSketch, KLLSketch, P2Quantile


class TestQuantileSketches(unittest.TestCase):
    def test_all_sketches_on_uniform(self):
        rng = np.random.default_rng(42)
        data = rng.uniform(10.0, 100.0, size=6000)
        true_99 = float(np.quantile(data, 0.99))
        p2 = P2Quantile(0.99)
        gk = GKSketch(eps=0.005)
        kll = KLLSketch(k=128, seed=1)
        dd = DDSketch(alpha=0.01)
        for v in data.tolist():
            p2.add(v); gk.add(v); kll.add(v); dd.add(v)
        self.assertLess(abs(p2.quantile() - true_99), 5.0)
        self.assertLess(abs(gk.quantile(0.99) - true_99), 2.0)
        self.assertLess(abs(kll.quantile(0.99) - true_99), 2.5)
        self.assertLess(abs(dd.quantile(0.99) - true_99) / true_99, 0.02)
        self.assertGreater(gk.memory_bytes(), 0)
        self.assertEqual(p2.memory_bytes(), 160)

    def test_gk_p99_not_max_fallback(self):
        rng = np.random.default_rng(7)
        data = (rng.pareto(a=1.25, size=5000) + 1.0) * 10.0
        gk = GKSketch(eps=0.01)
        for v in data.tolist():
            gk.add(v)
        est = gk.quantile(0.99)
        self.assertLess(est, float(np.max(data)))

    def test_kll_exact_weight_conservation(self):
        for k in [8, 16, 32, 128]:
            kll = KLLSketch(k=k, seed=3)
            for i in range(10000):
                kll.add(float(i))
            self.assertEqual(kll.total_weight(), 10000)

    def test_ddsketch_near_zero_and_large_value(self):
        dd_small = DDSketch(alpha=0.01)
        for v in [1e-15, 1e-14, 1e-13, 5e-13]:
            dd_small.add(v)
        self.assertEqual(dd_small.zero_count, 0)
        self.assertGreater(dd_small.quantile(0.5), 0.0)

        dd_big = DDSketch(alpha=0.01)
        dd_big.add(1e308)
        est = dd_big.quantile(0.5)
        self.assertTrue(np.isfinite(est))


if __name__ == "__main__":
    unittest.main()
