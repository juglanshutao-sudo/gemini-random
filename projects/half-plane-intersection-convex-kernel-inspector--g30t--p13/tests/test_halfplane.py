import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from halfplane_kernel import polygon_convex_kernel, polygon_signed_area


class TestHalfPlaneKernel(unittest.TestCase):
    def test_convex_square_equals_own_kernel(self):
        sq = [(0.0, 0.0), (4.0, 0.0), (4.0, 4.0), (0.0, 4.0)]
        k = polygon_convex_kernel(sq)
        self.assertAlmostEqual(abs(polygon_signed_area(k)), 16.0, places=5)

    def test_nakano_pentagon_exact_kernel_area(self):
        # Classic Nakano pentagon with unique reflex vertex
        pent = [(0.0, 4620.0), (0.0, -4620.0), (23100.0, -385.0), (22176.0, 0.0), (23100.0, 385.0)]
        k = polygon_convex_kernel(pent)
        self.assertAlmostEqual(abs(polygon_signed_area(k)), 113430240.0, delta=10.0)

    def test_u_shape_non_star_has_empty_kernel(self):
        u = [(0, 0), (6, 0), (6, 6), (4, 6), (4, 2), (2, 2), (2, 6), (0, 6)]
        k = polygon_convex_kernel(u)
        self.assertEqual(k, [])


    def test_large_coordinates_not_clipped(self):
        big = [(0.0, 0.0), (2e6, 0.0), (2e6, 2e6), (0.0, 2e6)]
        self.assertAlmostEqual(abs(polygon_signed_area(polygon_convex_kernel(big))), 4e12, delta=1e5)


if __name__ == "__main__":
    unittest.main()
