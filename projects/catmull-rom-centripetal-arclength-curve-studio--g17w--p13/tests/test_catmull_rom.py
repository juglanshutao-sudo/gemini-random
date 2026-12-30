import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from catmull_rom import eval_catmull_rom_segment, max_discrete_curvature, sample_polyline_arclength


class TestCatmullRom(unittest.TestCase):
    def test_interpolates_endpoints(self):
        p0, p1, p2, p3 = (0.0, 0.0), (1.0, 2.0), (3.0, 2.0), (4.0, 0.0)
        for alpha in (0.0, 0.5, 1.0):
            c = eval_catmull_rom_segment(p0, p1, p2, p3, alpha=alpha, samples=50)
            self.assertTrue(np.allclose(c[0], p1, atol=1e-9))
            self.assertTrue(np.allclose(c[-1], p2, atol=1e-9))

    def test_centripetal_avoids_uniform_curvature_spike(self):
        # Uneven short-long-short spacing triggers overshoot in uniform Catmull-Rom
        pts = [(0.0, 0.0), (0.02, 1.0), (1.0, 1.0), (1.02, 0.0)]
        u = eval_catmull_rom_segment(*pts, alpha=0.0, samples=100)
        c = eval_catmull_rom_segment(*pts, alpha=0.5, samples=100)
        self.assertLess(max_discrete_curvature(c), max_discrete_curvature(u))

    def test_arclength_reparameterization_uniform_steps(self):
        pts = [(0.0, 0.0), (0.2, 1.5), (2.0, 1.2), (3.0, 0.0)]
        c = eval_catmull_rom_segment(*pts, alpha=0.5, samples=120)
        u = sample_polyline_arclength(c, 25)
        steps = np.linalg.norm(np.diff(u, axis=0), axis=1)
        self.assertLess(float(np.std(steps) / np.mean(steps)), 0.02)


if __name__ == "__main__":
    unittest.main()
