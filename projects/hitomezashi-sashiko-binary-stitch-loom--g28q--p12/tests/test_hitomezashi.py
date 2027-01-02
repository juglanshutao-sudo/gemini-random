import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from hitomezashi import generate_hitomezashi, two_color_regions, export_svg

class TestHitomezashi(unittest.TestCase):
    def test_two_coloring_invariants_both_axes(self):
        rb = [1, 0, 1, 1, 0, 1]
        cb = [0, 1, 1, 0, 1, 0]
        colors = two_color_regions(rb, cb)
        # Verify EVERY internal vertical AND horizontal boundary obeys parity flip
        for r in range(len(colors)):
            for c in range(len(colors[0])):
                if c + 1 < len(colors[0]):
                    cross_v = ((r & 1) == cb[c + 1])
                    self.assertEqual(colors[r][c] ^ colors[r][c + 1], 1 if cross_v else 0)
                if r + 1 < len(colors):
                    cross_h = ((c & 1) == rb[r + 1])
                    self.assertEqual(colors[r][c] ^ colors[r + 1][c], 1 if cross_h else 0)

    def test_validation_and_svg(self):
        with self.assertRaises(ValueError):
            generate_hitomezashi([0, 2], [0, 1])
        with self.assertRaises(ValueError):
            generate_hitomezashi([0, 1], [0, 1], cell=float("nan"))
        svg = export_svg("0101", "1010", cell=15.0)
        self.assertTrue(svg.startswith("<svg ") and svg.endswith("</svg>"))

if __name__ == "__main__":
    unittest.main()
