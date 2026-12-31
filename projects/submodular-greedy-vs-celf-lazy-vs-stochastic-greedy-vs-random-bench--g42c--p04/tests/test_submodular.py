import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from submodular import celf_lazy_greedy, make_facility_location, random_subset, standard_greedy, stochastic_greedy


class TestSubmodular(unittest.TestCase):
    def test_celf_exact_and_stochastic_close(self):
        S = make_facility_location(60, dim=4, seed=3)
        _, v1, e1 = standard_greedy(S, 10)
        _, v2, e2 = celf_lazy_greedy(S, 10)
        _, v3, _ = stochastic_greedy(S, 10, eps=0.05, seed=3)
        _, v4, _ = random_subset(S, 10, seed=3)
        self.assertAlmostEqual(v1, v2, places=6)
        self.assertLess(e2, e1)
        self.assertGreater(v3 / v1, 0.96)
        self.assertGreater(v1, v4)


if __name__ == "__main__":
    unittest.main()
