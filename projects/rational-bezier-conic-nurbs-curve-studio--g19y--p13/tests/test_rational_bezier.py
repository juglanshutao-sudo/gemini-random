import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rational_bezier import quarter_circle_arc


class TestRationalBezier(unittest.TestCase):
    def test_exact_unit_circle_radius(self):
        arc = quarter_circle_arc(81)
        radii = np.linalg.norm(arc, axis=1)
        self.assertLess(float(np.max(np.abs(radii - 1.0))), 1e-14)


if __name__ == "__main__":
    unittest.main()
