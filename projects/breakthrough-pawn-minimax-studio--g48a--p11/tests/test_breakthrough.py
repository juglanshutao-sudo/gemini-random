import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from breakthrough_engine import BreakthroughBoard


class TestBreakthrough(unittest.TestCase):
    def test_immediate_win_detection(self):
        b = BreakthroughBoard(6)
        b.grid = [[0] * 6 for _ in range(6)]
        b.grid[1][2] = 1
        b.grid[2][5] = -1
        b.turn = 1
        mv = b.best_move(depth=2)
        self.assertEqual(mv[2], 0)
        b.apply(mv)
        self.assertEqual(b.winner, 1)
        with self.assertRaises(ValueError):
            b.apply((2, 5, 3, 5))

    def test_initial_legal_moves_count(self):
        b = BreakthroughBoard(8)
        # Front row of 8 white pawns: 6 inner have 3 moves, 2 edge have 2 moves -> 22 moves
        self.assertEqual(len(b.legal_moves()), 22)


if __name__ == "__main__":
    unittest.main()
