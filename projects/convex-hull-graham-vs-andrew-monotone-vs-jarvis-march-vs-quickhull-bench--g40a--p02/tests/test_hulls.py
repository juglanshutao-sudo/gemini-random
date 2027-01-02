import unittest
from src.convex_hulls import make_point_cloud, andrew_monotone, graham_scan, jarvis_march, quickhull, hull_area


class TestConvexHulls(unittest.TestCase):
    def test_all_algorithms_agree_on_hull_size_and_area(self):
        for dist in ("disk", "circle", "gaussian"):
            pts = make_point_cloud(120, dist=dist, seed=5)
            hulls = [fn(pts) for fn in (andrew_monotone, graham_scan, jarvis_march, quickhull)]
            sizes = [len(h) for h in hulls]
            areas = [hull_area(h) for h in hulls]
            self.assertEqual(len(set(sizes)), 1)
            for a in areas[1:]:
                self.assertAlmostEqual(areas[0], a, places=8)
            for h in hulls[1:]:
                self.assertEqual(hulls[0], h)

    def test_collinear_and_square_boundary(self):
        cases = [
            [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)],
            [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0), (0.0, 3.0)],
            [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (1.0, 0.5), (1.0, 1.0), (0.0, 1.0)],
        ]
        for pts in cases:
            hulls = [fn(pts) for fn in (andrew_monotone, graham_scan, jarvis_march, quickhull)]
            for h in hulls[1:]:
                self.assertEqual(hulls[0], h)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            make_point_cloud(10, dist="unknown")
        with self.assertRaises(ValueError):
            make_point_cloud(-1, dist="disk")


if __name__ == "__main__":
    unittest.main()
