import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from bspline_engine import clamped_uniform_knots, cox_de_boor_basis, evaluate_bspline


class TestBSplineEngine(unittest.TestCase):
    def test_partition_of_unity_and_endpoint_interpolation(self):
        ctrl = np.array([[0.0, 0.0], [1.0, 2.0], [3.0, 3.0], [4.0, 0.0], [6.0, 1.0]])
        knots = clamped_uniform_knots(len(ctrl), degree=3)
        for u in np.linspace(0.0, 1.0, 25):
            s = sum(cox_de_boor_basis(i, 3, float(u), knots) for i in range(len(ctrl)))
            self.assertAlmostEqual(s, 1.0, places=10)
        curve = evaluate_bspline(ctrl, degree=3, n_samples=50)
        np.testing.assert_allclose(curve[0], ctrl[0], atol=1e-10)
        np.testing.assert_allclose(curve[-1], ctrl[-1], atol=1e-10)


if __name__ == "__main__":
    unittest.main()
