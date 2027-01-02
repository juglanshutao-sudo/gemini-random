import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from marching_squares import Metaball, metaball_field, extract_isocontours as marching_squares


class TestMarchingSquares(unittest.TestCase):
    def test_single_metaball_closed_contour(self):
        xs = np.linspace(-2.0, 2.0, 41)
        ys = np.linspace(-2.0, 2.0, 41)
        field = metaball_field([Metaball(0.0, 0.0, 1.0)], xs, ys)
        segs = marching_squares(field, xs, ys, iso=1.0)
        self.assertGreater(len(segs), 20)
        for (x1, y1), (x2, y2) in segs:
            self.assertAlmostEqual(np.hypot(x1, y1), 1.0, delta=0.1)

    def test_saddle_cases_5_and_10_exact_topology_flip(self):
        xs = np.array([0.0, 1.0])
        ys = np.array([0.0, 1.0])
        # Case 5: v0=2, v1=0, v2=2, v3=0 => saddle_val = (4-0)/(4-0) = 1.0
        f5 = np.array([[2.0, 0.0], [0.0, 2.0]])
        s_above = marching_squares(f5, xs, ys, iso=0.5)   # saddle 1.0 > 0.5 => connected (e0-e1, e2-e3)
        s_below = marching_squares(f5, xs, ys, iso=1.5)   # saddle 1.0 < 1.5 => separated (e0-e3, e1-e2)
        self.assertEqual(len(s_above), 2)
        self.assertEqual(len(s_below), 2)
        self.assertNotEqual(s_above, s_below)
        # Case 10: opposite diagonal
        f10 = np.array([[0.0, 2.0], [2.0, 0.0]])
        self.assertNotEqual(marching_squares(f10, xs, ys, iso=0.5), marching_squares(f10, xs, ys, iso=1.5))

    def test_shape_mismatch_raises(self):
        with self.assertRaises(ValueError):
            marching_squares(np.zeros((3, 3)), np.array([0.0, 1.0]), np.array([0.0, 1.0]), iso=0.5)


if __name__ == "__main__":
    unittest.main()
