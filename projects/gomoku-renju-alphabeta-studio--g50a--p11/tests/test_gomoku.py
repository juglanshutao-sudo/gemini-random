import unittest
from src.gomoku_engine import GomokuBoard


class TestGomoku(unittest.TestCase):
    def test_win_and_post_win_guard(self):
        b = GomokuBoard(9)
        for i in range(4):
            b.play(4, i)
            b.play(0, i)
        self.assertEqual(b.play(4, 4), 1)
        self.assertTrue(b.is_over())
        self.assertIsNone(b.best_move())
        with self.assertRaises(ValueError):
            b.play(8, 8)

    def test_ai_blocks_immediate_four(self):
        b = GomokuBoard(9)
        for c in (2, 3, 4, 5):
            b.grid[4][c] = 1
        b.moves_played = 4
        b.turn = -1
        mv = b.best_move(depth=2)
        self.assertIn(mv, {(4, 1), (4, 6)})


if __name__ == "__main__":
    unittest.main()
