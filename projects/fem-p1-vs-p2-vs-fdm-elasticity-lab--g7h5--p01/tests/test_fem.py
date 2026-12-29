import math, unittest, sys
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

    def test_exact_h_ratio_convergence_orders(self):
        for fn, exp_l2 in [(solve_fdm, 2.0), (solve_fem_p1, 2.0), (solve_fem_p2, 3.0)]:
            ra, rb = fn(63), fn(127)
            ord_l2 = math.log(ra["L2"] / rb["L2"]) / math.log(ra["h"] / rb["h"])
            self.assertAlmostEqual(ord_l2, exp_l2, delta=0.05)

    def test_p2_rejects_even_dof(self):
        with self.assertRaises(ValueError):
            solve_fem_p2(16)

if __name__ == "__main__":
    unittest.main()
