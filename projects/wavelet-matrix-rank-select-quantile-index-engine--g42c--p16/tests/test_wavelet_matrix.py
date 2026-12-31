import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wavelet_matrix import WaveletMatrix


class TestWaveletMatrix(unittest.TestCase):
    def test_access_rank_select_quantile_range_freq(self):
        arr = [5, 4, 5, 5, 2, 1, 5, 6, 1, 3, 5, 0]
        wm = WaveletMatrix(arr)
        for i, v in enumerate(arr):
            self.assertEqual(wm.access(i), v)
        for sym in range(8):
            positions = [i for i, v in enumerate(arr) if v == sym]
            for end in range(len(arr) + 1):
                self.assertEqual(wm.rank(sym, end), arr[:end].count(sym))
            for k, pos in enumerate(positions):
                self.assertEqual(wm.select(sym, k), pos)
            self.assertEqual(wm.select(sym, len(positions)), -1)
        for l, r in ((0, len(arr)), (2, 9), (4, 11)):
            sub = sorted(arr[l:r])
            for k in range(len(sub)):
                self.assertEqual(wm.quantile(l, r, k), sub[k])
            for lo, hi in ((0, 3), (2, 6), (5, 6), (0, 10)):
                expected = sum(1 for x in arr[l:r] if lo <= x < hi)
                self.assertEqual(wm.range_freq(l, r, lo, hi), expected)

    def test_empty_and_bool_rejection(self):
        wm0 = WaveletMatrix([])
        self.assertEqual(wm0.rank(0, 0), 0)
        self.assertEqual(wm0.select(0, 0), -1)
        self.assertEqual(wm0.range_freq(0, 0, 0, 5), 0)
        wm = WaveletMatrix([1, 2, 3])
        with self.assertRaises(TypeError):
            wm.rank(True, 2)


if __name__ == "__main__":
    unittest.main()
