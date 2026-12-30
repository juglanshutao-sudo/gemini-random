import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dfo_bench import rosenbrock, run_dfo_solver


class TestDFO(unittest.TestCase):
    def test_2d_rosenbrock_solvers(self):
        for m in ("Nelder-Mead", "Powell", "COBYLA", "Diff-Evol"):
            out = run_dfo_solver(m, rosenbrock, dim=2, seed=1, maxfev=2500)
            self.assertLess(out["fun"], 1.0)
            self.assertGreater(out["fev"], 0)


if __name__ == "__main__":
    unittest.main()
