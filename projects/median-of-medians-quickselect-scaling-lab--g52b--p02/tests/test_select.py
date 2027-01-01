import random, unittest
from src.select_algos import select_sort, select_quickselect_last, select_quickselect_med3, select_bfprt


class TestSelectAlgos(unittest.TestCase):
    def test_exact_equivalence(self):
        rng = random.Random(5202)
        for arr in (
            [rng.randint(-50, 50) for _ in range(120)],
            list(range(100)),
            [7] * 80 + [1, 9],
        ):
            for k in (0, len(arr) // 3, len(arr) // 2, len(arr) - 1):
                exp, _ = select_sort(arr, k)
                for fn in (select_quickselect_last, select_quickselect_med3, select_bfprt):
                    got, _ = fn(arr, k)
                    self.assertEqual(got, exp)

    def test_validation(self):
        with self.assertRaises(ValueError):
            select_bfprt([], 0)
        with self.assertRaises(ValueError):
            select_bfprt([1, 2], 5)


if __name__ == "__main__":
    unittest.main()
