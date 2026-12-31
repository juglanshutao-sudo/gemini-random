import unittest
import numpy as np
from src.metaballs import eval_field, marching_squares_segments


class TestMetaballs(unittest.TestCase):
    def test_isocontour_segments_extracted(self):
        xs = np.linspace(-3.0, 3.0, 31)
        ys = np.linspace(-3.0, 3.0, 31)
        F = eval_field([(0.0, 0.0, 1.2)], xs, ys)
        segs = marching_squares_segments(F, xs, ys, iso=1.0)
        self.assertGreater(len(segs), 10)


if __name__ == "__main__":
    unittest.main()
