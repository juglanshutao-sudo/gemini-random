import unittest
from src.fractal_escape import cantor_dust_squares, cantor_dust_hausdorff_dim, smooth_escape_grid, export_cantor_svg


class TestFractalStudio(unittest.TestCase):
    def test_cantor_and_escape(self):
        self.assertEqual(len(cantor_dust_squares(3)), 64)
        self.assertAlmostEqual(cantor_dust_hausdorff_dim(), 1.2618595071429148, places=6)
        g_m = smooth_escape_grid(40, 30, 32, "mandelbrot")
        g_j = smooth_escape_grid(40, 30, 32, "julia")
        self.assertEqual(g_m.shape, (30, 40))
        self.assertEqual(g_j.shape, (30, 40))
        svg = export_cantor_svg(2)
        self.assertTrue(svg.startswith("<svg") and svg.endswith("</svg>"))
