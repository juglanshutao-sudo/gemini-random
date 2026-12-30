import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sutherland_hodgman import clip_polygon, signed_area
class TestClip(unittest.TestCase):
    def test_square_overlap_area_exact(self):
        sq1 = [(0, 0), (4, 0), (4, 4), (0, 4)]
        sq2 = [(2, 2), (6, 2), (6, 6), (2, 6)]
        res = clip_polygon(sq1, sq2)
        self.assertAlmostEqual(abs(signed_area(res)), 4.0, places=6)
    def test_disjoint_returns_empty(self):
        sq1 = [(0, 0), (1, 0), (1, 1), (0, 1)]
        sq2 = [(5, 5), (6, 5), (6, 6), (5, 6)]
        self.assertEqual(clip_polygon(sq1, sq2), [])
if __name__ == "__main__": unittest.main()
