import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from submodular import (
    celf_lazy_greedy,
    make_facility_location_matrix,
    random_subset,
    standard_greedy,
    stochastic_greedy,
)


class TestSubmodular(unittest.TestCase):
    def test_celf_matches_greedy_exactly(self):
        S = make_facility_location_matrix(60, seed=5)
        s1, v1, e1 = standard_greedy(S, k=10)
        s2, v2, e2 = celf_lazy_greedy(S, k=10)
        _, v3, _ = stochastic_greedy(S, k=10, eps=0.05, seed=5)
        _, v4, _ = random_subset(S, k=10, seed=5)
        self.assertAlmostEqual(v1, v2, places=6)
        self.assertEqual(s1, s2)
        self.assertLess(e2, e1)
        self.assertGreaterEqual(v3, 0.95 * v1)
        self.assertLessEqual(v4, v1 + 1e-6)

    def test_k_zero_and_bounds(self):
        S = make_facility_location_matrix(12, seed=9)
        for fn in (standard_greedy, celf_lazy_greedy, stochastic_greedy, random_subset):
            sel, val, ev = fn(S, 0)
            self.assertEqual((sel, val, ev), ([], 0.0, 0))
            with self.assertRaises(ValueError):
                fn(S, 13)
            with self.assertRaises(ValueError):
                fn(S, -1)
        with self.assertRaises(ValueError):
            stochastic_greedy(S, 3, eps=0.0)
        sel, val, _ = standard_greedy(S, 12)
        self.assertEqual(len(sel), 12)


if __name__ == "__main__":
    unittest.main()
