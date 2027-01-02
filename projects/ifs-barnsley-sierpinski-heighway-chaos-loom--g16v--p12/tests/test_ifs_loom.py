import math
import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ifs_loom import sample_ifs, estimate_box_counting_dimension


class TestIFSLoom(unittest.TestCase):
    def test_sierpinski_box_dimension_near_log3_over_log2(self):
        pts = sample_ifs("sierpinski", n_points=35000, seed=11)
        d = estimate_box_counting_dimension(pts)
        self.assertAlmostEqual(d, math.log(3.0) / math.log(2.0), delta=0.12)

    def test_determinism_and_validation(self):
        p1 = sample_ifs("barnsley_fern", n_points=2000, seed=99)
        p2 = sample_ifs("barnsley_fern", n_points=2000, seed=99)
        self.assertTrue(np.allclose(p1, p2))
        with self.assertRaises(ValueError):
            sample_ifs("unknown_fractal", n_points=100)
        with self.assertRaises(ValueError):
            sample_ifs("sierpinski", n_points=0)


if __name__ == "__main__":
    unittest.main()
