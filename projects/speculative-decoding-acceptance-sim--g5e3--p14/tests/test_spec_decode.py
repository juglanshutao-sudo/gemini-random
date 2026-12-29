import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from spec_decode import speculative_step, theoretical_acceptance_rate, expected_tokens_per_step


class TestSpecDecode(unittest.TestCase):
    def test_exact_distribution_preservation(self):
        rng = np.random.default_rng(7)
        p = np.array([0.5, 0.3, 0.15, 0.05])
        q = np.array([0.25, 0.25, 0.25, 0.25])
        counts = np.zeros(4)
        for _ in range(12000):
            toks, _ = speculative_step(p, q, 3, rng)
            for t in toks:
                counts[t] += 1
        emp = counts / counts.sum()
        tv = 0.5 * float(np.sum(np.abs(emp - p)))
        self.assertLess(tv, 0.015)

    def test_expected_tokens_formula(self):
        p = np.array([0.5, 0.5])
        beta = theoretical_acceptance_rate(p, p)
        self.assertAlmostEqual(beta, 1.0)
        self.assertAlmostEqual(expected_tokens_per_step(beta, 4), 5.0)


if __name__ == "__main__":
    unittest.main()
