import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sutherland_hodgman import clip_polygon, signed_area, is_convex

class TestClipV2(unittest.TestCase):
    def test_overlap_and_cw_clip_winding(self):
        subj = [(0, 0), (4, 0), (4, 4), (0, 4)]
        clip_ccw = [(2, 2), (6, 2), (6, 6), (2, 6)]
        clip_cw = list(reversed(clip_ccw))
        self.assertAlmostEqual(abs(signed_area(clip_polygon(subj, clip_ccw))), 4.0, places=6)
        self.assertAlmostEqual(abs(signed_area(clip_polygon(subj, clip_cw))), 4.0, places=6)

    def test_touching_edges_returns_empty_and_concave_clip_raises(self):
        s1 = [(0, 0), (2, 0), (2, 2), (0, 2)]
        s2 = [(2, 0), (4, 0), (4, 2), (2, 2)]
        self.assertEqual(clip_polygon(s1, s2), [])
        concave = [(0, 0), (4, 0), (4, 4), (2, 1), (0, 4)]
        self.assertFalse(is_convex(concave))
        with self.assertRaises(ValueError):
            clip_polygon(s1, concave)

    def test_concave_subject_clipped_by_convex_window(self):
        concave_subj = [(0, 0), (4, 0), (4, 4), (2, 1), (0, 4)]
        clip = [(1, 0), (3, 0), (3, 3), (1, 3)]
        out = clip_polygon(concave_subj, clip)
        self.assertGreater(abs(signed_area(out)), 3.0)

if __name__ == "__main__":
    unittest.main()
