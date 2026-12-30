import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ear_clip import ear_clip_triangulate, polygon_signed_area


class TestEarClip(unittest.TestCase):
    def test_non_convex_polygon_area_conservation(self):
        poly = [(0,0), (4,0), (4,4), (2,1.5), (0,4)]
        tris = ear_clip_triangulate(poly)
        self.assertEqual(len(tris), len(poly) - 2)
        tri_area = sum(abs(polygon_signed_area([poly[a], poly[b], poly[c]])) for a, b, c in tris)
        self.assertAlmostEqual(tri_area, abs(polygon_signed_area(poly)), places=9)


if __name__ == "__main__":
    unittest.main()
