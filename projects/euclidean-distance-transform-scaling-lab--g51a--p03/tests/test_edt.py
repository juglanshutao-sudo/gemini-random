import math
import random
import unittest
from src.edt_algos import edt_felzenszwalb, edt_danielsson_4sed, edt_chamfer_3_4, edt_brute_force


class TestEDTAlgos(unittest.TestCase):
    def test_exact_match_with_bruteforce(self):
        rng = random.Random(42)
        mask = [[1 if rng.random() < 0.1 else 0 for _ in range(16)] for _ in range(16)]
        mask[3][5] = 1
        ref = edt_brute_force(mask)
        fh = edt_felzenszwalb(mask)
        d4 = edt_danielsson_4sed(mask)
        ch = edt_chamfer_3_4(mask)
        for r in range(16):
            for c in range(16):
                self.assertAlmostEqual(fh[r][c], ref[r][c], places=9)
                self.assertLess(abs(d4[r][c] - ref[r][c]), 0.15)
                self.assertLess(abs(ch[r][c] - ref[r][c]), 1.2)

    def test_v2_validation_and_empty(self):
        self.assertTrue(math.isinf(edt_felzenszwalb([[0, 0], [0, 0]])[0][0]))
        with self.assertRaises(ValueError):
            edt_felzenszwalb(["01", "10"])
        with self.assertRaises(ValueError):
            edt_felzenszwalb([[0, 2], [0, 1]])


if __name__ == "__main__":
    unittest.main()
