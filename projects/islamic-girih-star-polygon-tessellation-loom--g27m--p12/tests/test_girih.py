import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from girih import polygon_hankin_segments, generate_girih_grid, export_svg

class TestGirih(unittest.TestCase):
    def test_cw_and_ccw_polygons_produce_equal_segments(self):
        ccw = [(0,0), (100,0), (100,100), (0,100)]
        cw = list(reversed(ccw))
        self.assertEqual(len(polygon_hankin_segments(ccw, 60.0)), len(polygon_hankin_segments(cw, 60.0)))
        self.assertGreater(len(polygon_hankin_segments(cw, 60.0)), 0)

    def test_square_and_hex_hankin_svg_autofit(self):
        sq = generate_girih_grid(3, 3, 80.0, 60.0, "square")
        hx = generate_girih_grid(3, 3, 80.0, 60.0, "hex")
        self.assertGreater(len(sq), 50); self.assertGreater(len(hx), 70)
        svg = export_svg(hx)
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("viewBox=", svg)

if __name__ == "__main__":
    unittest.main()
