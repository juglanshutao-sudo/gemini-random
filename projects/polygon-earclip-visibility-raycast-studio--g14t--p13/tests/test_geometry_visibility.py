import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from geometry_visibility import ear_clip_triangulate, point_in_polygon, signed_area, visibility_polygon


class TestGeometryVisibility(unittest.TestCase):
    def test_nonconvex_ear_clip_area_conservation(self):
        # L-shaped non-convex polygon (area = 4*4 - 2*2 = 12)
        poly = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]
        tris = ear_clip_triangulate(poly)
        self.assertEqual(len(tris), len(poly) - 2)
        tri_area = sum(abs(signed_area(list(t))) for t in tris)
        self.assertAlmostEqual(tri_area, 12.0, places=9)

    def test_visibility_polygon_inside_square(self):
        sq = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        segs = [(sq[i], sq[(i + 1) % 4]) for i in range(4)]
        vis = visibility_polygon((5.0, 5.0), segs)
        self.assertAlmostEqual(abs(signed_area(vis)), 100.0, places=3)
        self.assertTrue(point_in_polygon((5.0, 5.0), sq))
        self.assertFalse(point_in_polygon((12.0, 5.0), sq))


if __name__ == "__main__":
    unittest.main()
