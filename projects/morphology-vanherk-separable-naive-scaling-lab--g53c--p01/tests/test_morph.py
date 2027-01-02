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
        for r in (0, 1, 2, 5, 12):
            ref = naive_2d_dilate(grid, r)
            self.assertEqual(separable_1d_dilate(grid, r), ref)
            self.assertEqual(deque_separable_dilate(grid, r), ref)
            self.assertEqual(vanherk_dilate(grid, r), ref)

    def test_validation_guards(self):
        with self.assertRaises(ValueError):
            vanherk_dilate([], 1)
        with self.assertRaises(ValueError):
            vanherk_dilate([[1.0]], -1)
        with self.assertRaises(ValueError):
            vanherk_dilate([[1.0]], True)
        with self.assertRaises(ValueError):
            vanherk_dilate([[float("nan")]], 1)


if __name__ == "__main__":
    unittest.main()
