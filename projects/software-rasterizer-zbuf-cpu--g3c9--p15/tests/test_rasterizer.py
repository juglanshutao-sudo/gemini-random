import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rasterizer import SoftwareRasterizer, clip_polygon_near


class TestSoftwareRasterizer(unittest.TestCase):
    def test_zbuffer_occlusion_near_wins(self):
        r = SoftwareRasterizer(64, 64)
        n = [np.array([0.0, 0.0, 1.0])] * 3
        uv = [np.array([0.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0])]
        # Draw NEAR red triangle first (z=0.2), then FAR blue triangle (z=0.8)
        near_v = [np.array([-0.5, -0.5, 0.2, 1.0]), np.array([0.5, -0.5, 0.2, 1.0]), np.array([0.0, 0.5, 0.2, 1.0])]
        far_v = [np.array([-0.5, -0.5, 0.8, 1.0]), np.array([0.5, -0.5, 0.8, 1.0]), np.array([0.0, 0.5, 0.8, 1.0])]
        r.draw_triangle(near_v, n, uv, np.array([1.0, 0.0, 0.0]))
        r.draw_triangle(far_v, n, uv, np.array([0.0, 0.0, 1.0]))
        center = r.color[32, 32]
        self.assertGreater(center[0], center[2])

    def test_near_plane_clipping_no_crash(self):
        verts = [
            (np.array([0.0, 0.0, -1.0, -0.5]), np.array([0, 1, 0]), np.array([0, 0])),
            (np.array([1.0, 0.0, 1.0, 1.5]), np.array([0, 1, 0]), np.array([1, 0])),
            (np.array([0.0, 1.0, 1.0, 1.5]), np.array([0, 1, 0]), np.array([0, 1])),
        ]
        clipped = clip_polygon_near(verts, w_min=0.05)
        self.assertEqual(len(clipped), 4)  # 1 behind + 2 in front -> quad
        for v in clipped:
            self.assertGreaterEqual(v[0][3], 0.05 - 1e-9)

    def test_rendered_pngs_exist(self):
        res = Path(__file__).resolve().parent.parent / "results"
        self.assertTrue((res / "render_scene.png").exists())
        self.assertTrue((res / "zbuffer_depth.png").exists())


if __name__ == "__main__":
    unittest.main()
