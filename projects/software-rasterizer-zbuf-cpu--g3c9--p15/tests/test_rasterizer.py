import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rasterizer import SoftwareRasterizer, clip_polygon_near, look_at


class TestSoftwareRasterizerV2(unittest.TestCase):
    def test_look_at_collinear_up_no_nan(self):
        for eye in (np.array([0., 5., 0.]), np.array([0., -5., 0.])):
            m = look_at(eye, np.array([0., 0., 0.]), np.array([0., 1., 0.]))
            self.assertTrue(np.all(np.isfinite(m)))
            self.assertTrue(np.allclose(m[:3, :3] @ m[:3, :3].T, np.eye(3), atol=1e-6))

    def test_backface_culling_when_enabled(self):
        r = SoftwareRasterizer(64, 64)
        n = [np.array([0., 0., 1.])] * 3
        uv = [np.array([0., 0.]), np.array([1., 0.]), np.array([0., 1.])]
        # Clockwise in NDC (+x right, +y up -> in screen +y down this has positive signed area -> backfacing)
        cw = [np.array([-0.5, 0.5, 0.3, 1.0]), np.array([0.5, 0.5, 0.3, 1.0]), np.array([0.0, -0.5, 0.3, 1.0])]
        r.draw_triangle(cw, n, uv, np.array([1., 0., 0.]), cull_backfaces=True)
        self.assertTrue(np.isinf(r.zbuf).all())

    def test_zbuffer_occlusion_and_near_clip(self):
        r = SoftwareRasterizer(64, 64)
        n = [np.array([0., 0., 1.])] * 3
        uv = [np.array([0., 0.]), np.array([1., 0.]), np.array([0., 1.])]
        near_v = [np.array([-0.5, -0.5, 0.2, 1.0]), np.array([0.5, -0.5, 0.2, 1.0]), np.array([0.0, 0.5, 0.2, 1.0])]
        far_v = [np.array([-0.5, -0.5, 0.8, 1.0]), np.array([0.5, -0.5, 0.8, 1.0]), np.array([0.0, 0.5, 0.8, 1.0])]
        r.draw_triangle(near_v, n, uv, np.array([1., 0., 0.]))
        r.draw_triangle(far_v, n, uv, np.array([0., 0., 1.]))
        self.assertGreater(r.color[32, 32][0], r.color[32, 32][2])


if __name__ == "__main__":
    unittest.main()
