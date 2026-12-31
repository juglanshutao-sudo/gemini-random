import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from metaballs import evaluate_field, marching_squares


class TestMetaballs(unittest.TestCase):
    def test_isocontour_segments(self):
        xs = np.linspace(-3, 3, 40)
        ys = np.linspace(-3, 3, 40)
        F = evaluate_field(xs, ys, [(-0.8, 0.0, 1.0), (0.8, 0.0, 1.0)])
        segs = marching_squares(F, xs, ys, iso=1.0)
        self.assertGreater(len(segs), 10)

    def test_saddle_disambiguation_and_validation(self):
        # Case 5: v00=2, v11=2, v10=0, v01=0; center = 1.0
        F = np.array([[2.0, 0.0], [0.0, 2.0]])
        xs = np.array([0.0, 1.0])
        ys = np.array([0.0, 1.0])
        segs_sep = marching_squares(F, xs, ys, iso=1.5)  # center 1.0 < 1.5 -> separate high corners (e0-e3, e1-e2)
        segs_con = marching_squares(F, xs, ys, iso=0.5)  # center 1.0 >= 0.5 -> connect high corners (e0-e1, e2-e3)
        self.assertEqual(len(segs_sep), 2)
        self.assertEqual(len(segs_con), 2)
        self.assertNotEqual(segs_sep, segs_con)
        with self.assertRaises(ValueError):
            marching_squares(np.zeros((2, 3)), np.array([0.0, 1.0]), np.array([0.0, 1.0]), iso=1.0)


if __name__ == "__main__":
    unittest.main()
