import random
import unittest
from src.box_algos import (
    naive_2d_box,
    separable_1d_box,
    sliding_separable_box,
    integral_image_box,
)


class TestBoxAlgos(unittest.TestCase):
    def test_agreement_unit_scale(self):
        rng = random.Random(11)
        g = [[rng.random() for _ in range(20)] for _ in range(18)]
        for r in (0, 1, 3, 7):
            ref = naive_2d_box(g, r)
            for fn in (separable_1d_box, sliding_separable_box, integral_image_box):
                out = fn(g, r)
                max_err = max(abs(out[y][x] - ref[y][x]) for y in range(18) for x in range(20))
                self.assertLess(max_err, 1e-12)

    def test_validation(self):
        with self.assertRaises(ValueError):
            integral_image_box([], 1)
        with self.assertRaises(ValueError):
            integral_image_box([[1.0]], -2)
        with self.assertRaises(ValueError):
            integral_image_box([[float("inf")]], 1)


if __name__ == "__main__":
    unittest.main()
