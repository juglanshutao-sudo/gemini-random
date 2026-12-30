import unittest
from src.benchmark import (
    gen_random_ksat,
    gen_structured_deadend_unsat,
    solve_2sat_tarjan,
    solve_cdcl,
    solve_dpll,
    solve_walksat,
    verify_model,
)


class TestSATBenchmarkV2(unittest.TestCase):
    def test_2sat_equivalence_and_walksat(self):
        cls = [[1, 2], [-1, 2], [-2, 3], [-3, -1]]
        st1, m1 = solve_2sat_tarjan(3, cls)
        st2, m2, _ = solve_dpll(3, cls)
        st3, m3, _, _ = solve_cdcl(3, cls)
        st4, m4, _ = solve_walksat(3, cls, max_flips=500, seed=1)
        self.assertEqual(st1, "SAT")
        self.assertEqual(st2, "SAT")
        self.assertEqual(st3, "SAT")
        self.assertEqual(st4, "SAT")
        for m in (m1, m2, m3, m4):
            self.assertTrue(verify_model(cls, m))

    def test_structured_unsat_cdcl_beats_dpll_decisions(self):
        nv, cls = gen_structured_deadend_unsat(8)
        st_d, _, dec_d = solve_dpll(nv, cls)
        st_c, _, dec_c, _ = solve_cdcl(nv, cls)
        self.assertEqual(st_d, "UNSAT")
        self.assertEqual(st_c, "UNSAT")
        self.assertLess(dec_c, dec_d)

    def test_budget_exhaustion_returns_unknown(self):
        nv, cls = gen_structured_deadend_unsat(10)
        st_d, _, _ = solve_dpll(nv, cls, max_decisions=2)
        self.assertEqual(st_d, "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
