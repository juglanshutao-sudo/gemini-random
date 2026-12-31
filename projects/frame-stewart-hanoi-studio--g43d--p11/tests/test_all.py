import unittest
from src.core import frame_stewart_table, generate_frame_stewart_moves, verify_moves


class TestFrameStewart(unittest.TestCase):
    def test_known_optimal_sequence(self):
        # OEIS A007664: 0, 1, 3, 5, 9, 13, 17, 25, 33, 41, 49, 65, 81
        dp, _ = frame_stewart_table(12)
        self.assertEqual(dp, [0, 1, 3, 5, 9, 13, 17, 25, 33, 41, 49, 65, 81])

    def test_move_generation_and_verification(self):
        dp, _ = frame_stewart_table(10)
        for n in range(0, 11):
            moves = generate_frame_stewart_moves(n)
            self.assertEqual(len(moves), dp[n])
            self.assertTrue(verify_moves(n, moves))

    def test_validation(self):
        with self.assertRaises(ValueError):
            frame_stewart_table(-1)
        with self.assertRaises(ValueError):
            generate_frame_stewart_moves(True)


    def test_v2_peg_validation(self):
        with self.assertRaises(ValueError):
            generate_frame_stewart_moves(2, src=0, dst=0, aux1=1, aux2=2)
        with self.assertRaises(ValueError):
            verify_moves(1, [(0, 3)], src=0, dst=9)

if __name__ == "__main__":
    unittest.main()
