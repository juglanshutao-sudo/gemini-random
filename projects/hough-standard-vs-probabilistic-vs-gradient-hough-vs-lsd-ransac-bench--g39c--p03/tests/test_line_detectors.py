import math
import unittest
import numpy as np
from src.line_detectors import (
    canonicalize_line, make_line_scene, standard_hough,
    progressive_probabilistic_hough, gradient_hough, sequential_ransac, evaluate_lines,
)


class TestLineDetectors(unittest.TestCase):
    def test_canonicalize_theta_wrap_no_sign_flip(self):
        """R2 P0 regression: theta near pi wrapping to 0 must negate rho."""
        th, rh = canonicalize_line(math.pi - 1e-15, 0.5)
        self.assertAlmostEqual(th, 0.0, places=9)
        self.assertAlmostEqual(rh, -0.5, places=9)

    def test_vertical_line_ransac_wrap(self):
        """R2 P0 regression: vertical line x = 0.4 has theta=0, rho=0.4 regardless of normal sign."""
        rng = np.random.default_rng(0)
        ys = np.linspace(-0.8, 0.8, 40)
        xs = np.full_like(ys, 0.4) + rng.normal(0.0, 0.005, size=len(ys))
        pts = np.column_stack([xs, ys])
        lines = sequential_ransac(pts, top_k=1, n_iter=60, seed=0)
        self.assertEqual(len(lines), 1)
        th, rh = lines[0]
        # Either (0, +0.4) or (pi-eps, -0.4) -> x*cos(th)+y*sin(th) == rh at (0.4, 0)
        self.assertAlmostEqual(0.4 * math.cos(th), rh, delta=0.03)

    def test_all_detectors_recover_lines(self):
        pts, gt = make_line_scene(4, 35, noise_sigma=0.015, outlier_ratio=0.20, seed=3)
        for pred in (
            standard_hough(pts, top_k=4),
            progressive_probabilistic_hough(pts, top_k=4, seed=3),
            gradient_hough(pts, top_k=4),
            sequential_ransac(pts, top_k=4, seed=3),
        ):
            f1, _ = evaluate_lines(gt, pred)
            self.assertGreaterEqual(f1, 0.50)

    def test_validation(self):
        with self.assertRaises(ValueError):
            make_line_scene(3, 20, outlier_ratio=1.0)
        with self.assertRaises(ValueError):
            standard_hough(np.zeros((10, 2)), rho_max=-1.0)


if __name__ == "__main__":
    unittest.main()
