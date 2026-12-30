import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from hitomezashi import generate_hitomezashi, two_color_regions, export_svg

class TestHitomezashi(unittest.TestCase):
    def test_bipartite_coloring_consistent_horizontally_and_vertically(self):
        rb = [1, 0, 1, 1, 0, 1]
        cb = [0, 1, 1, 0, 1, 0]
        col = two_color_regions(rb, cb)
        for r in range(len(col) - 1):
            for c in range(len(col[0])):
                cross = ((c & 1) == (rb[r + 1] & 1))
                self.assertEqual(col[r + 1][c] ^ col[r][c], 1 if cross else 0)
        svg = export_svg(rb, cb)
        self.assertIn("<svg", svg)

if __name__ == "__main__":
    unittest.main()
