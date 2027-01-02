import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from greiner_hormann import greiner_hormann, polygon_area


class TestGreinerHormann(unittest.TestCase):
    def test_overlapping_and_collinear_and_vertex_on_edge(self):
        sq1 = [(0, 0), (2, 0), (2, 2), (0, 2)]
        sq2 = [(1, 1), (3, 1), (3, 3), (1, 3)]
        inter = greiner_hormann(sq1, sq2, "intersection")
        self.assertAlmostEqual(sum(polygon_area(p) for p in inter), 1.0, places=5)

        # V2 fix (R5 #10): collinear overlapping squares -> exact area 2.0
        sq_col = [(1, 0), (3, 0), (3, 2), (1, 2)]
        inter_col = greiner_hormann(sq1, sq_col, "intersection")
        self.assertAlmostEqual(sum(polygon_area(p) for p in inter_col), 2.0, places=4)

        # V2 fix: vertex-on-edge diamond/square -> area strictly < 4.0 and > 0
        sq_v = [(1, 0), (3, 1), (2, 3), (0, 2)]
        inter_v = greiner_hormann(sq1, sq_v, "intersection")
        area_v = sum(polygon_area(p) for p in inter_v)
        self.assertGreater(area_v, 1.5)
        self.assertLess(area_v, 3.0)


if __name__ == "__main__":
    unittest.main()
