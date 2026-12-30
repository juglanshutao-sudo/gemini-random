import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tcb_spline import compute_tcb_tangents, sample_tcb_spline


class TestTCBSplineV2(unittest.TestCase):
    def test_coincident_no_loop_and_bounds(self):
        pts = np.array([[0.0, 0.0], [1.0, 1.0], [1.0, 1.0], [2.0, 0.0]])
        curve = sample_tcb_spline(pts, samples_per_seg=10)
        self.assertTrue(np.allclose(curve[10:21], [1.0, 1.0]))
        with self.assertRaises(ValueError):
            compute_tcb_tangents(pts, tension=5.0)
        with self.assertRaises(ValueError):
            sample_tcb_spline(pts, samples_per_seg=0)


if __name__ == "__main__":
    unittest.main()
