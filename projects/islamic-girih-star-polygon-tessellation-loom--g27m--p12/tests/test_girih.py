import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from girih import generate_girih_grid, export_svg

class TestGirih(unittest.TestCase):
    def test_square_and_hex_hankin_svg(self):
        sq = generate_girih_grid(3, 3, 80.0, 60.0, "square")
        hx = generate_girih_grid(3, 3, 80.0, 60.0, "hex")
        self.assertGreater(len(sq), 50)
        self.assertGreater(len(hx), 70)
        svg = export_svg(sq, 240, 240)
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("</svg>", svg)

if __name__ == "__main__":
    unittest.main()
