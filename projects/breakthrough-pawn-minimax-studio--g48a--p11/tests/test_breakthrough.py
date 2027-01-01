import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from breakthrough_engine import BreakthroughBoard


class TestBreakthrough(unittest.TestCase):
    def test_immediate_win_and_depth_guard(self):
        b = BreakthroughBoard(6)
        b.grid = [[0] * 6 for _ in range(6)]
        b.grid[1][2] = 1
        b.grid[2][5] = -1
        b.turn = 1
        for bad in (0, -2, True):
            with self.assertRaises(ValueError):
                b.best_move(depth=bad)
        mv = b.best_move(depth=2)
        self.assertEqual(mv[2], 0)
        b.apply(mv)
        self.assertEqual(b.winner, 1)

    def test_initial_legal_moves_count(self):
        self.assertEqual(len(BreakthroughBoard(8).legal_moves()), 22)


if __name__ == "__main__":
    unittest.main()
