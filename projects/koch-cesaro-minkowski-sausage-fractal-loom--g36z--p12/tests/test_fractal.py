import unittest
from src.fractal_loom import FAMILIES, export_svg, generate_points, hausdorff_dimension

class TestFractalLoom(unittest.TestCase):
    def test_families_and_svg(self):
        for fam in FAMILIES:
            pts = generate_points(fam, 2)
            self.assertGreater(len(pts), 4)
            self.assertIn("<polyline", export_svg(pts))
            self.assertGreater(hausdorff_dimension(fam), 1.0)

    def test_validations(self):
        with self.assertRaises(ValueError): export_svg([])
        with self.assertRaises(ValueError): export_svg([(0, 0)], width=10, height=10, pad=20)
        with self.assertRaises(ValueError): generate_points("koch", True)

if __name__ == "__main__":
    unittest.main()
