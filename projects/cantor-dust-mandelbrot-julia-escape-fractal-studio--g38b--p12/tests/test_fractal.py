import unittest
import numpy as np
from src.fractal_escape import cantor_dust_squares, cantor_dust_hausdorff_dim, smooth_escape_grid, export_cantor_svg


class TestFractalStudio(unittest.TestCase):
    def test_cantor_and_smooth_escape(self):
        self.assertEqual(len(cantor_dust_squares(3)), 64)
        self.assertAlmostEqual(cantor_dust_hausdorff_dim(), 1.2618595071429148, places=6)
        g_j = smooth_escape_grid(40, 30, 32, "julia", julia_c=0j)
        self.assertGreaterEqual(float(np.min(g_j)), 0.0)
        with self.assertRaises(ValueError):
            export_cantor_svg(2, -10)
