import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from apollonian_gasket import Circle, descartes_curvatures, generate_gasket


class TestApollonianGasket(unittest.TestCase):
    def test_descartes_integer_quadruple(self):
        kp, km = descartes_curvatures(-1.0, 2.0, 2.0)
        self.assertAlmostEqual(kp, 3.0, places=9)
        self.assertAlmostEqual(km, 3.0, places=9)

    def test_generate_gasket_all_curvatures_valid(self):
        circles = generate_gasket(max_curvature=60.0, max_circles=150)
        self.assertGreater(len(circles), 40)
        # First generated circle after (-1, 2, 2) must have curvature 3
        self.assertAlmostEqual(circles[3].k, 3.0, places=5)


if __name__ == "__main__":
    unittest.main()
