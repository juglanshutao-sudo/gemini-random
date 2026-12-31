import unittest
from src.kakurasu import solve_kakurasu, verify_kakurasu


class TestKakurasuV2(unittest.TestCase):
    def test_solve_and_strict_binary_domain(self):
        sols = solve_kakurasu([9, 6, 12, 7, 10], [9, 5, 5, 14, 9])
        self.assertGreaterEqual(len(sols), 1)
        self.assertTrue(verify_kakurasu(sols[0], [9, 6, 12, 7, 10], [9, 5, 5, 14, 9]))
        # R5 regression: non-binary cell value 2 or bool must fail verification
        self.assertFalse(verify_kakurasu([[2]], [1], [1]))
        self.assertFalse(verify_kakurasu([[True]], [1], [1]))


if __name__ == "__main__":
    unittest.main()
