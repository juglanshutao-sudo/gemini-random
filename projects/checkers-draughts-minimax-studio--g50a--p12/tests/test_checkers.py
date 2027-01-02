import unittest
from src.checkers_engine import CheckersGame


class TestCheckers(unittest.TestCase):
    def test_mandatory_double_jump_and_king(self):
        g = CheckersGame()
        g.board = [[0] * 8 for _ in range(8)]
        g.board[5][0] = 1
        g.board[4][1] = -1
        g.board[2][3] = -1
        g.turn = 1
        moves = g.legal_moves()
        self.assertEqual(moves, [[(5, 0), (3, 2), (1, 4)]])
        g.apply_move(moves[0])
        self.assertEqual(g.board[1][4], 1)
        self.assertEqual(g.board[4][1], 0)
        self.assertEqual(g.board[2][3], 0)

    def test_ai_returns_legal_move(self):
        g = CheckersGame()
        m = g.best_move(depth=2)
        self.assertIn(m, g.legal_moves())


if __name__ == "__main__":
    unittest.main()
