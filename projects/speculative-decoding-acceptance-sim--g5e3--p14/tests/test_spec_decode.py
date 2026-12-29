import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from spec_decode import speculative_step, theoretical_acceptance_rate, expected_tokens_per_step, theoretical_speedup


class TestSpecDecodeV2(unittest.TestCase):
    def test_validation_and_disjoint_support(self):
        rng = np.random.default_rng(1)
        with self.assertRaises(ValueError):
            theoretical_acceptance_rate(np.array([1.0, 1.0]), np.array([0.5, 0.5]))
        with self.assertRaises(ValueError):
            speculative_step(np.array([0.5, 0.5]), np.array([1.0]), 2, rng)
        p = np.array([1.0, 0.0])
        q = np.array([0.0, 1.0])
        self.assertEqual(theoretical_acceptance_rate(p, q), 0.0)
        toks, acc = speculative_step(p, q, 3, rng)
        self.assertEqual(acc, 0)
        self.assertEqual(toks, [0])

    def test_exact_distribution_and_speedup(self):
        rng = np.random.default_rng(7)
        p = np.array([0.5, 0.3, 0.15, 0.05])
        q = np.array([0.25, 0.25, 0.25, 0.25])
        counts = np.zeros(4)
        for _ in range(10000):
            toks, _ = speculative_step(p, q, 3, rng)
            for t in toks:
                counts[t] += 1
        tv = 0.5 * float(np.sum(np.abs(counts / counts.sum() - p)))
        self.assertLess(tv, 0.02)
        self.assertGreater(theoretical_speedup(0.9, 4, 0.1), 2.5)


if __name__ == "__main__":
    unittest.main()
