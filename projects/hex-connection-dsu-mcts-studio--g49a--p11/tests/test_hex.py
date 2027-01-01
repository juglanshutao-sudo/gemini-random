import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from hex_engine import HexGame


class TestHex(unittest.TestCase):
    def test_red_vertical_win_and_ai(self):
        g = HexGame(4)
        for r in range(4):
            g.play(r, 1)
            if r < 3:
                g.play(r, 0)
        self.assertEqual(g.winner(), 1)
        g2 = HexGame(4)
        m = g2.best_move(playouts=10, seed=7)
        self.assertIn(m, g2.legal_moves())

    def test_validation(self):
        g = HexGame(4)
        with self.assertRaises(ValueError):
            g.play(-1, 0)
        with self.assertRaises(ValueError):
            g.best_move(playouts=0)


if __name__ == "__main__":
    unittest.main()
