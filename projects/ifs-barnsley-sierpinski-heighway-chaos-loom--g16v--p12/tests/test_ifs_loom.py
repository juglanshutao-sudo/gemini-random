import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ifs_loom import sample_ifs_chaos_game, estimate_box_counting_dimension


class TestIFSLoom(unittest.TestCase):
    def test_sierpinski_box_dimension_near_log3_over_log2(self):
        pts = sample_ifs_chaos_game("sierpinski", n_points=30000, seed=7)
        dim = estimate_box_counting_dimension(pts)
        self.assertAlmostEqual(dim, 1.585, delta=0.12)

    def test_barnsley_and_dragon_finite_bounds(self):
        for name in ("barnsley_fern", "heighway_dragon"):
            pts = sample_ifs_chaos_game(name, n_points=5000, seed=3)
            self.assertEqual(pts.shape, (5000, 2))
            self.assertGreater(estimate_box_counting_dimension(pts), 1.2)


if __name__ == "__main__":
    unittest.main()
