import random
import unittest
from src.algorithms import (
    lis_dp_quadratic,
    lis_fenwick_bit,
    lis_patience_binary,
    lis_segment_tree,
)


class TestLIS(unittest.TestCase):
    def test_all_four_agree(self):
        rng = random.Random(4503)
        cases = [
            [],
            [5],
            [3, 3, 3, 3],
            [10, 9, 2, 5, 3, 7, 101, 18],
            list(range(20, 0, -1)),
            list(range(25)),
            [rng.randint(-50, 50) for _ in range(120)],
        ]
        for seq in cases:
            expected = lis_dp_quadratic(seq)
            self.assertEqual(lis_patience_binary(seq), expected)
            self.assertEqual(lis_fenwick_bit(seq), expected)
            self.assertEqual(lis_segment_tree(seq), expected)


if __name__ == "__main__":
    unittest.main()
