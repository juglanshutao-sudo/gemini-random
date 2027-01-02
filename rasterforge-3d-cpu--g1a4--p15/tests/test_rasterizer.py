import unittest, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from rasterizer import make_torus, render_mesh

class TestRasterizer(unittest.TestCase):
    def test_torus_render_and_gbuffer_validity(self):
        v, n, uv, f = make_torus(nu=16, nv=10)
        res = render_mesh(v, n, uv, f, W=160, H=120)
        self.assertGreater(res["tris_drawn"], 50)
        cov = float(np.mean(np.isfinite(res["depth"])))
        self.assertGreater(cov, 0.15)
        # Normal vectors on shaded pixels must have unit length ~1.0
        finite = np.isfinite(res["depth"])
        norms = np.linalg.norm(res["normal"][finite], axis=1)
        self.assertAlmostEqual(float(np.mean(norms)), 1.0, places=3)

if __name__ == "__main__":
    unittest.main()
