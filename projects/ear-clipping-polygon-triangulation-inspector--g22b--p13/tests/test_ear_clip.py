import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ear_clip import triangulate_ear_clipping, signed_area

class TestEarClipV2(unittest.TestCase):
    def test_concave_area_conservation_and_degeneracy_guard(self):
        poly = [(0, 0), (4, 0), (4, 4), (2, 1.5), (0, 4)]
        tris = triangulate_ear_clipping(poly)
        self.assertEqual(len(tris), len(poly) - 2)
        total = sum(abs(signed_area([poly[i], poly[j], poly[k]])) for i, j, k in tris)
        self.assertAlmostEqual(total, abs(signed_area(poly)), places=6)
        with self.assertRaises(ValueError):
            triangulate_ear_clipping([(0, 0), (1, 0), (2, 0)])

if __name__ == "__main__":
    unittest.main()
