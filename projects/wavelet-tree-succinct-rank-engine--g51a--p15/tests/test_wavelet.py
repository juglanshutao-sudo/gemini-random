import random
import unittest
from src.wavelet_tree import WaveletTree


class TestWaveletTree(unittest.TestCase):
    def test_access_rank_quantile_range_freq(self):
        rng = random.Random(99)
        arr = [rng.randint(-10, 20) for _ in range(120)]
        wt = WaveletTree(arr)
        for i in range(len(arr)):
            self.assertEqual(wt.access(i), arr[i])
        for _ in range(40):
            l = rng.randrange(0, 100)
            r = rng.randrange(l + 1, 121)
            sub = sorted(arr[l:r])
            k = rng.randint(1, len(sub))
            self.assertEqual(wt.quantile(l, r, k), sub[k - 1])
            lo, hi = sorted([rng.randint(-12, 22), rng.randint(-12, 22)])
            exp_freq = sum(1 for x in sub if lo <= x <= hi)
            self.assertEqual(wt.range_freq(l, r, lo, hi), exp_freq)
            v = rng.randint(-12, 22)
            self.assertEqual(wt.rank(v, r), arr[:r].count(v))

    def test_v2_select_and_bool_guard(self):
        wt = WaveletTree([3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5])
        self.assertEqual(wt.select(5, 1), 4)
        self.assertEqual(wt.select(5, 2), 8)
        self.assertEqual(wt.select(5, 3), 10)
        self.assertEqual(wt.select(5, 4), -1)
        with self.assertRaises(TypeError):
            wt.rank(True, 5)

if __name__ == "__main__":
    unittest.main()
