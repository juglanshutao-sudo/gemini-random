import unittest
from src.benchmark import solve_2sat_tarjan, solve_dpll, solve_cdcl, solve_walksat, gen_pigeonhole, verify_model


class TestSATBenchmark(unittest.TestCase):
    def test_2sat_unsat_and_sat_equivalence(self):
        sat_cl = [[1, 2], [-1, 3], [-2, -3], [2, 3]]
        ok, m = solve_2sat_tarjan(3, sat_cl)
        self.assertTrue(ok)
        self.assertTrue(verify_model(sat_cl, m))
        unsat_cl = [[1, 2], [-1, 2], [1, -2], [-1, -2]]
        self.assertFalse(solve_2sat_tarjan(2, unsat_cl)[0])
        self.assertFalse(solve_dpll(2, unsat_cl)[0])
        self.assertFalse(solve_cdcl(2, unsat_cl)[0])

    def test_pigeonhole_unsat_proof(self):
        nv, cl = gen_pigeonhole(4, 3)
        self.assertFalse(solve_dpll(nv, cl)[0])
        self.assertFalse(solve_cdcl(nv, cl)[0])


if __name__ == "__main__":
    unittest.main()
