import math, unittest
from src.core import simplify_rdp, simplify_visvalingam_whyatt, hausdorff_to_polyline


class TestPolylineSimplification(unittest.TestCase):
    def test_rdp_respects_epsilon_bound(self):
        pts = [(i * 0.5, math.sin(i * 0.25) * 4.0 + 0.3 * math.cos(i * 1.1)) for i in range(80)]
        eps = 0.25
        simp = simplify_rdp(pts, eps)
        self.assertLess(len(simp), len(pts))
        self.assertLessEqual(hausdorff_to_polyline(pts, simp), eps + 1e-9)

    def test_vw_reduces_points_monotonically(self):
        pts = [(i * 0.5, math.sin(i * 0.25) * 4.0) for i in range(80)]
        s1 = simplify_visvalingam_whyatt(pts, 0.05)
        s2 = simplify_visvalingam_whyatt(pts, 0.5)
        self.assertGreaterEqual(len(s1), len(s2))
        self.assertGreaterEqual(len(s2), 2)


if __name__ == "__main__":
    unittest.main()
