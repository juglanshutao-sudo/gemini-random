import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from run_benchmark import solve_fdm, solve_fem_p1, solve_fem_p2

class TestFEMBenchmark(unittest.TestCase):
    def test_p2_beats_p1_and_fdm_at_equal_dof(self):
        r_fdm = solve_fdm(63)
        r_p1 = solve_fem_p1(63)
        r_p2 = solve_fem_p2(63)
        self.assertLess(r_p2["L2"], r_p1["L2"] * 0.15)
        self.assertLess(r_p2["H1"], r_p1["H1"] * 0.15)
        self.assertLess(r_p2["L2"], r_fdm["L2"] * 0.15)

    def test_convergence_orders(self):
        p1_a, p1_b = solve_fem_p1(31), solve_fem_p1(63)
        p2_a, p2_b = solve_fem_p2(31), solve_fem_p2(63)
        import math
        ord_p1 = math.log(p1_a["L2"] / p1_b["L2"]) / math.log(63 / 31)
        ord_p2 = math.log(p2_a["L2"] / p2_b["L2"]) / math.log(63 / 31)
        self.assertGreater(ord_p1, 1.85)
        self.assertGreater(ord_p2, 2.85)

if __name__ == "__main__":
    unittest.main()
