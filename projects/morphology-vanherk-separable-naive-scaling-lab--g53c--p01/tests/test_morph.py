import random
import unittest
from src.morph_algos import (
    naive_2d_dilate,
    separable_1d_dilate,
    deque_separable_dilate,
    vanherk_dilate,
)


class TestMorphAlgos(unittest.TestCase):
    def test_exact_equivalence_across_radii(self):
        rng = random.Random(42)
        grid = [[rng.uniform(-10.0, 10.0) for _ in range(19)] for _ in range(17)]
        for r in (0, 1, 2, 5, 12, 20):
            ref = naive_2d_dilate(grid, r)
            self.assertEqual(separable_1d_dilate(grid, r), ref)
            self.assertEqual(deque_separable_dilate(grid, r), ref)
            self.assertEqual(vanherk_dilate(grid, r), ref)

    def test_r1_boundary_corner_max_and_1x1(self):
        # Regression test for R1 P0: k >= n but radius < n - 1
        g = [[0.0, 0.0, 10.0]]
        self.assertEqual(vanherk_dilate(g, 1), [[0.0, 10.0, 10.0]])
        g2 = [[0.0, 0.0, 0.0, 0.0, 9.0]]
        self.assertEqual(vanherk_dilate(g2, 2), naive_2d_dilate(g2, 2))
        self.assertEqual(vanherk_dilate([[42.0]], 3), [[42.0]])

    def test_validation_guards(self):
        with self.assertRaises(ValueError):
            vanherk_dilate([], 1)
        with self.assertRaises(ValueError):
            vanherk_dilate([[1.0]], -1)
        with self.assertRaises(ValueError):
            vanherk_dilate([[1.0]], True)
        with self.assertRaises(ValueError):
            vanherk_dilate([[float("nan")]], 1)
        with self.assertRaises(ValueError):
            vanherk_dilate([[10**400]], 1)


if __name__ == "__main__":
    unittest.main()
