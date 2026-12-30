import math
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from marching_squares import Metaball, extract_isocontours, metaball_field


class TestMarchingSquares(unittest.TestCase):
    def test_single_circle_perimeter_accuracy(self):
        xs = np.linspace(-2.0, 2.0, 81)
        ys = np.linspace(-2.0, 2.0, 81)
        field = metaball_field([Metaball(0.0, 0.0, 1.0)], xs, ys)
        segs = extract_isocontours(field, xs, ys, iso=1.0)
        perim = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)
        self.assertAlmostEqual(perim, 2.0 * math.pi, delta=0.12)

    def test_saddle_disambiguation_produces_two_segments(self):
        xs = np.array([0.0, 1.0])
        ys = np.array([0.0, 1.0])
        # Case 5 saddle: bl=2, br=0, tr=2, tl=0
        field = np.array([[2.0, 0.0], [0.0, 2.0]])
        segs = extract_isocontours(field, xs, ys, iso=1.0)
        self.assertEqual(len(segs), 2)


if __name__ == "__main__":
    unittest.main()
