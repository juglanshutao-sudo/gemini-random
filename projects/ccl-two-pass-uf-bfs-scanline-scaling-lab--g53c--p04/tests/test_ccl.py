import random
import unittest
from src.ccl_algos import (
    bfs_flood_ccl,
    dfs_flood_ccl,
    two_pass_uf_ccl,
    run_length_scanline_ccl,
)


class TestCCLAlgos(unittest.TestCase):
    def test_exact_canonical_equivalence(self):
        rng = random.Random(99)
        for p in (0.0, 0.25, 0.59, 0.85, 1.0):
            grid = [[1 if rng.random() < p else 0 for _ in range(28)] for _ in range(24)]
            ref_lbl, ref_k = bfs_flood_ccl(grid)
            for fn in (dfs_flood_ccl, two_pass_uf_ccl, run_length_scanline_ccl):
                lbl, k = fn(grid)
                self.assertEqual(k, ref_k)
                self.assertEqual(lbl, ref_lbl)

    def test_validation(self):
        with self.assertRaises(ValueError):
            two_pass_uf_ccl([])
        with self.assertRaises(ValueError):
            two_pass_uf_ccl([[2]])
        with self.assertRaises(ValueError):
            two_pass_uf_ccl([[True]])


if __name__ == "__main__":
    unittest.main()
