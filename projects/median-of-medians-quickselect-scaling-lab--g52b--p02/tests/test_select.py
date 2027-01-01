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
                exp, c_sort = select_sort(arr, k)
                self.assertIsNone(c_sort)
                for fn in (select_quickselect_last, select_quickselect_med3, select_bfprt):
                    got, comps = fn(arr, k)
                    self.assertEqual(got, exp)
                    self.assertGreater(comps, 0)

    def test_v2_nan_and_bool_rejected(self):
        for fn in (select_sort, select_quickselect_last, select_quickselect_med3, select_bfprt):
            with self.assertRaises(ValueError):
                fn([1.0, float("nan"), 2.0], 1)
            with self.assertRaises(ValueError):
                fn([True, False], 0)
            with self.assertRaises(ValueError):
                fn([], 0)


if __name__ == "__main__":
    unittest.main()
