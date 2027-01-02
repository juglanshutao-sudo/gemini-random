import math
import unittest
from src.knotwork import CelticGrid, export_svg, trace_knot_strands


class TestCelticKnotworkV2(unittest.TestCase):
    def test_coprime_plait_and_two_pass_svg(self):
        for cols, rows in ((3, 5), (4, 6), (5, 5)):
            g = CelticGrid(cols=cols, rows=rows, h_walls=set(), v_walls=set())
            self.assertEqual(len(trace_knot_strands(g)), math.gcd(cols, rows))
        svg = export_svg(CelticGrid(cols=3, rows=5, h_walls=set(), v_walls=set()))
        self.assertIn("<svg", svg)
        self.assertIn("<line ", svg)

    def test_h_and_v_break_walls_change_topology(self):
        g_open = CelticGrid(cols=3, rows=5, h_walls=set(), v_walls=set())
        g_h = CelticGrid(cols=3, rows=5, h_walls={(1, 2)}, v_walls=set())
        g_v = CelticGrid(cols=3, rows=5, h_walls=set(), v_walls={(1, 2)})
        self.assertEqual(len(trace_knot_strands(g_open)), 1)
        self.assertGreater(len(trace_knot_strands(g_h)), 1)
        self.assertGreater(len(trace_knot_strands(g_v)), 1)


if __name__ == "__main__":
    unittest.main()
