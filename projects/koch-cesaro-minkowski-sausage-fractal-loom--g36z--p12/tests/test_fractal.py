import unittest
from src.fractal_loom import FAMILIES, export_svg, generate_points, hausdorff_dimension

class TestFractalLoom(unittest.TestCase):
    def test_families_and_svg(self):
        for fam in FAMILIES:
            pts = generate_points(fam, 2)
            self.assertGreater(len(pts), 4)
            svg = export_svg(pts)
            self.assertIn("<polyline", svg)
            self.assertGreater(hausdorff_dimension(fam), 1.0)

    def test_empty_svg_raises(self):
        with self.assertRaises(ValueError):
            export_svg([])

if __name__ == "__main__":
    unittest.main()
