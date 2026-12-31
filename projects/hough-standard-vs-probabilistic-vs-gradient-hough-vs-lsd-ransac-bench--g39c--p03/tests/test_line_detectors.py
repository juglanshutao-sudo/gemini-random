import unittest
from src.line_detectors import (
    generate_line_scene, standard_hough, probabilistic_hough,
    gradient_hough, sequential_ransac, match_lines_f1,
)


class TestLineDetectors(unittest.TestCase):
    def test_all_detectors_recover_lines(self):
        pts, norms, gt = generate_line_scene(n_lines=4, pts_per_line=70, outlier_ratio=0.2, seed=42)
        for est in [
            standard_hough(pts, 4),
            probabilistic_hough(pts, 4, seed=42),
            gradient_hough(pts, norms, 4),
            sequential_ransac(pts, 4, seed=42),
        ]:
            f1, ang = match_lines_f1(gt, est)
            self.assertGreaterEqual(f1, 0.75)
            self.assertLess(ang, 4.0)
