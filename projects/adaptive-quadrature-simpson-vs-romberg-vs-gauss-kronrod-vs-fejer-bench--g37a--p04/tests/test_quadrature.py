import unittest
from src.quadrature import SOLVERS, PROBLEMS


class TestQuadrature(unittest.TestCase):
    def test_all_engines_accurate_on_smooth_and_runge(self):
        for pname in ["Runge Peak", "Oscillatory"]:
            fn, a, b, exact = PROBLEMS[pname]
            for sname, solver in SOLVERS.items():
                val, ev = solver(fn, a, b, tol=1e-9)
                self.assertGreater(ev, 0)
                self.assertLess(abs(val - exact), 1e-7, f"{sname} failed on {pname}: err={abs(val - exact)}")

    def test_endpoint_singularity_gk15(self):
        fn, a, b, exact = PROBLEMS["Endpoint Sqrt"]
        val, ev = SOLVERS["Gauss-Kronrod (G7/K15)"](fn, a, b, tol=1e-10)
        self.assertLess(abs(val - exact), 1e-9)


if __name__ == "__main__":
    unittest.main()
