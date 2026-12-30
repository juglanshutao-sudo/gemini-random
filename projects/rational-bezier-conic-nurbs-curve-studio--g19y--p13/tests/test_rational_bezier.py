import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rational_bezier import classify_conic, eval_rational_bezier, quarter_circle_arc


class TestRationalBezierV2(unittest.TestCase):
    def test_circle_conic_and_nan_guards(self):
        arc = quarter_circle_arc(81)
        self.assertLess(float(np.max(np.abs(np.linalg.norm(arc, axis=1) - 1.0))), 1e-14)
        self.assertEqual(classify_conic(1.0, 0.7071, 1.0), "ellipse")
        self.assertEqual(classify_conic(1.0, 1.0, 1.0), "parabola")
        self.assertEqual(classify_conic(1.0, 2.0, 1.0), "hyperbola")
        with self.assertRaises(ValueError):
            eval_rational_bezier([[0, 0], [1, 1], [2, 0]], [1.0, float("nan"), 1.0], 0.5)


if __name__ == "__main__":
    unittest.main()
