import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wavelet_matrix import WaveletMatrix


class TestWaveletMatrix(unittest.TestCase):
    def test_access_rank_quantile(self):
        arr = [5, 1, 9, 3, 5, 2, 8, 5, 0, 7]
        wm = WaveletMatrix(arr)
        for i, v in enumerate(arr):
            self.assertEqual(wm.access(i), v)
        self.assertEqual(wm.rank(5, 8), 3)
        self.assertEqual(wm.rank(5, 5), 2)
        sub = sorted(arr[2:9])
        for k in range(len(sub)):
            self.assertEqual(wm.quantile(2, 9, k), sub[k])


if __name__ == "__main__":
    unittest.main()
