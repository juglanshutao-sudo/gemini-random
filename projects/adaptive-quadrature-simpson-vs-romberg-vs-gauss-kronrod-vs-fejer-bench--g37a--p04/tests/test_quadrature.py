import unittest
from src.quadrature import SOLVERS, make_problem, quad_fejer2


class TestQuadrature(unittest.TestCase):
    def test_all_engines_accurate_on_all_families(self):
        for fam in ["Runge Peak", "Oscillatory", "Endpoint Sqrt"]:
            fn, a, b, exact = make_problem(fam, seed=11)
            for sname, solver in SOLVERS.items():
                val, ev = solver(fn, a, b, tol=1e-9)
                self.assertGreater(ev, 0)
                self.assertLess(abs(val - exact), 1e-6, f"{sname} failed on {fam}: err={abs(val - exact)}")

    def test_edge_cases_and_nested_fejer(self):
        for sname, solver in SOLVERS.items():
            with self.assertRaises(ValueError):
                solver(lambda x: x, 0.0, 1.0, tol=0.0)
            v0, ev0 = solver(lambda x: x, 1.0, 1.0, tol=1e-8)
            self.assertEqual((v0, ev0), (0.0, 0))
        with self.assertRaises(ValueError):
            quad_fejer2(lambda x: x, 0.0, 1.0, max_order=3)
