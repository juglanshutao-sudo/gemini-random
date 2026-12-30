import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tcb_spline import compute_tcb_tangents, sample_tcb_spline


class TestTCBSpline(unittest.TestCase):
    def test_interpolates_control_points_and_tension_1_linear(self):
        pts = np.array([[0.0, 0.0], [1.0, 2.0], [3.0, 0.5], [4.0, 2.5]])
        ds, dd = compute_tcb_tangents(pts, tension=1.0, continuity=0.0, bias=0.0)
        self.assertTrue(np.allclose(ds, 0.0))
        self.assertTrue(np.allclose(dd, 0.0))
        curve = sample_tcb_spline(pts, tension=0.0, continuity=0.0, bias=0.0, samples_per_seg=10)
        self.assertTrue(np.allclose(curve[0], pts[0]))
        self.assertTrue(np.allclose(curve[10], pts[1]))
        self.assertTrue(np.allclose(curve[-1], pts[-1]))


if __name__ == "__main__":
    unittest.main()
