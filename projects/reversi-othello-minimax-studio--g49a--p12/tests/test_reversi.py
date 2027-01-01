import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from reversi_engine import ReversiGame


class TestReversi(unittest.TestCase):
    def test_opening_moves_and_ai(self):
        g = ReversiGame()
        self.assertEqual(len(g.legal_moves()), 4)
        m = g.best_move(depth=2)
        g.play(*m)
        self.assertEqual(g.scores(), (4, 1))

    def test_r5_terminal_turn0_guard_and_disc_eval(self):
        g = ReversiGame()
        g.board = [[1] * 6 for _ in range(6)]
        g.board[0][0] = g.board[0][5] = g.board[5][0] = g.board[5][5] = 2
        g.turn = 0
        self.assertEqual(g.legal_moves(), [])
        self.assertGreater(g.evaluate(1), 0)
        self.assertLess(g.evaluate(2), 0)
        with self.assertRaises(ValueError):
            g.play(0, 0)
        with self.assertRaises(ValueError):
            g.best_move(depth=1)


if __name__ == "__main__":
    unittest.main()
