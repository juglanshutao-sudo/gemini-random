import random
import unittest
from src.median_algos import (
    naive_sort_median,
    quickselect_median,
    huang_histogram_median,
    separable_approx_median,
    mae_score,
)


class TestMedianAlgos(unittest.TestCase):
    def test_exact_equivalence_and_approx_contract(self):
        rng = random.Random(7)
        img = [[rng.randint(0, 255) for _ in range(20)] for _ in range(18)]
        for r in (0, 1, 2, 4):
            ref = naive_sort_median(img, r)
            self.assertEqual(quickselect_median(img, r), ref)
            self.assertEqual(huang_histogram_median(img, r), ref)
            approx = separable_approx_median(img, r)
            self.assertEqual((len(approx), len(approx[0])), (18, 20))
            self.assertTrue(all(0 <= v <= 255 for row in approx for v in row))
            if r == 0:
                self.assertEqual(approx, ref)
        self.assertEqual(separable_approx_median([[77]], 2), [[77]])

    def test_salt_pepper_denoising(self):
        clean = [[128] * 16 for _ in range(16)]
        noisy = [list(r) for r in clean]
        noisy[5][5] = 0
        noisy[8][9] = 255
        den = huang_histogram_median(noisy, 1)
        self.assertEqual(mae_score(den, clean), 0.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            huang_histogram_median([[256]], 1)
        with self.assertRaises(ValueError):
            huang_histogram_median([[1]], -1)
        with self.assertRaises(ValueError):
            huang_histogram_median([[True]], 1)
        with self.assertRaises(ValueError):
            mae_score([], [])


if __name__ == "__main__":
    unittest.main()
