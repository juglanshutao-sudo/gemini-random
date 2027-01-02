import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bspline_engine import open_uniform_knots, cox_de_boor_basis, de_boor_eval_point, evaluate_bspline


class TestBSplineEngine(unittest.TestCase):
    def test_de_boor_matches_cox_de_boor_and_partition_of_unity(self):
        pts = np.array([[0.0, 0.0], [1.0, 2.0], [2.5, -1.0], [4.0, 1.5], [5.0, 0.0]])
        knots = open_uniform_knots(len(pts), 3)
        for u in np.linspace(0.0, 1.0, 11):
            basis = [cox_de_boor_basis(i, 3, float(u), knots) for i in range(len(pts))]
            self.assertAlmostEqual(sum(basis), 1.0, places=9)
            p_cox = sum(b * pts[i] for i, b in enumerate(basis))
            p_db = de_boor_eval_point(pts, 3, knots, float(u))
            self.assertTrue(np.allclose(p_cox, p_db, atol=1e-9))
        curve = evaluate_bspline(pts, degree=3, n_samples=50)
        self.assertTrue(np.allclose(curve[0], pts[0]))
        self.assertTrue(np.allclose(curve[-1], pts[-1]))

    def test_invalid_knots_rejected(self):
        pts = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 0.0], [3.0, 1.0]])
        with self.assertRaises(ValueError):
            evaluate_bspline(pts, degree=2, knots=np.array([0.0, 0.5, 1.0]))
        with self.assertRaises(ValueError):
            evaluate_bspline(pts, degree=2, knots=np.array([0.0, 0.0, 0.6, 0.4, 1.0, 1.0, 1.0]))


if __name__ == "__main__":
    unittest.main()
