import unittest
from src.convex_hulls import make_point_cloud, graham_scan, andrew_monotone_chain, jarvis_march, quickhull, hull_area


class TestConvexHulls(unittest.TestCase):
    def test_exact_agreement_across_all_four(self):
        for dist in ("disk", "circle", "gauss"):
            pts = make_point_cloud(80, dist, seed=3)
            h_and = andrew_monotone_chain(pts)
            a_ref = hull_area(h_and)
            s_ref = set(h_and)
            for fn in (graham_scan, jarvis_march, quickhull):
                h = fn(pts)
                self.assertEqual(set(h), s_ref)
                self.assertAlmostEqual(hull_area(h), a_ref, places=9)


if __name__ == "__main__":
    unittest.main()
