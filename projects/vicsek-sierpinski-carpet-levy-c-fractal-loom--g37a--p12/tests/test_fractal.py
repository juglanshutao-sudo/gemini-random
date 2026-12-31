import math, unittest
from src.fractal_loom import levy_c_points, vicsek_squares, sierpinski_carpet_squares, hausdorff_dimension, export_svg


class TestFractalLoom(unittest.TestCase):
    def test_counts_dimensions_and_svg(self):
        self.assertEqual(len(levy_c_points(4)), (1 << 4) + 1)
        self.assertEqual(len(vicsek_squares(3)), 5 ** 3)
        self.assertEqual(len(sierpinski_carpet_squares(3)), 8 ** 3)
        self.assertAlmostEqual(hausdorff_dimension("vicsek"), math.log(5) / math.log(3), places=10)
        self.assertIn("<svg", export_svg("levy", 3))
        with self.assertRaises(ValueError):
            levy_c_points(True)
