import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from geometry_visibility import ear_clip_triangulate, point_in_polygon, signed_area, visibility_polygon


class TestGeometryVisibility(unittest.TestCase):
    def test_nonconvex_cw_and_collinear(self):
        # CW L-shape with collinear midpoint
        poly = list(reversed([(0, 0), (2, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]))
        tris = ear_clip_triangulate(poly)
        self.assertEqual(len(tris), 4)
        self.assertAlmostEqual(sum(abs(signed_area(list(t))) for t in tris), 12.0, places=9)

    def test_visibility_with_pillar_occlusion_and_empty(self):
        self.assertEqual(visibility_polygon((0, 0), []), [])
        sq = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        pillar = [(4.0, 4.0), (6.0, 4.0), (6.0, 6.0), (4.0, 6.0)]
        segs = [(sq[i], sq[(i + 1) % 4]) for i in range(4)] + [(pillar[i], pillar[(i + 1) % 4]) for i in range(4)]
        vis = visibility_polygon((2.0, 5.0), segs)
        area = abs(signed_area(vis))
        # Pillar blocks region behind it, so visible area strictly < 96 (100 - 4)
        self.assertLess(area, 92.0)
        self.assertGreater(area, 50.0)
        self.assertTrue(point_in_polygon((2.0, 5.0), sq))


if __name__ == "__main__":
    unittest.main()
