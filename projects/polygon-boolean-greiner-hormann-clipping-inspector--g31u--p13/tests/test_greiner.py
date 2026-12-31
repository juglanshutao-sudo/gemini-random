import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from greiner_hormann import clip_polygons, polygon_area


class TestGreinerHormann(unittest.TestCase):
    def test_overlapping_squares_areas(self):
        sq1 = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
        sq2 = [(1.0, 1.0), (3.0, 1.0), (3.0, 3.0), (1.0, 3.0)]
        ix = clip_polygons(sq1, sq2, "intersection")
        un = clip_polygons(sq1, sq2, "union")
        df = clip_polygons(sq1, sq2, "difference")
        self.assertAlmostEqual(sum(abs(polygon_area(p)) for p in ix), 1.0, places=5)
        self.assertAlmostEqual(sum(abs(polygon_area(p)) for p in un), 7.0, places=5)
        self.assertAlmostEqual(sum(abs(polygon_area(p)) for p in df), 3.0, places=5)

    def test_disjoint_polygons(self):
        sq1 = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        sq2 = [(5.0, 5.0), (6.0, 5.0), (6.0, 6.0), (5.0, 6.0)]
        self.assertEqual(clip_polygons(sq1, sq2, "intersection"), [])
        self.assertEqual(len(clip_polygons(sq1, sq2, "union")), 2)


if __name__ == "__main__":
    unittest.main()
