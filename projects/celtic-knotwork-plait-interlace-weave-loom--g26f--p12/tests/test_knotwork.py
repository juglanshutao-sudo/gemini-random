import math
import unittest
from src.knotwork import CelticGrid, export_svg, trace_knot_strands


class TestCelticKnotwork(unittest.TestCase):
    def test_coprime_plait_forms_exact_gcd_strands_and_svg(self):
        for cols, rows in ((3, 5), (4, 6), (5, 5)):
            g = CelticGrid(cols=cols, rows=rows, h_walls=set(), v_walls=set())
            strands = trace_knot_strands(g)
            self.assertEqual(len(strands), math.gcd(cols, rows))
        svg = export_svg(CelticGrid(cols=3, rows=5, h_walls=set(), v_walls=set()))
        self.assertIn("<svg", svg)
        self.assertIn("<polygon", svg)

    def test_break_wall_changes_topology(self):
        g_open = CelticGrid(cols=3, rows=5, h_walls=set(), v_walls=set())
        g_wall = CelticGrid(cols=3, rows=5, h_walls={(1, 2)}, v_walls=set())
        s_open = trace_knot_strands(g_open)
        s_wall = trace_knot_strands(g_wall)
        self.assertEqual(len(s_open), 1)
        self.assertGreater(len(s_wall), 1)


if __name__ == "__main__":
    unittest.main()
