import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from reversi_engine import ReversiGame


class TestReversi(unittest.TestCase):
    def test_opening_moves_and_ai(self):
        g = ReversiGame()
        self.assertEqual(len(g.legal_moves()), 4)
        m = g.best_move(depth=2)
        g.play(*m)
        b, w = g.scores()
        self.assertEqual((b, w), (4, 1))

    def test_validation(self):
        g = ReversiGame()
        with self.assertRaises(ValueError):
            g.play(0, 0)
        with self.assertRaises(ValueError):
            g.best_move(depth=0)


if __name__ == "__main__":
    unittest.main()
