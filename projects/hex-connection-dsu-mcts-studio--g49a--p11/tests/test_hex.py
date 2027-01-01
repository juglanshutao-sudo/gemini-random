import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from hex_engine import HexGame


class TestHex(unittest.TestCase):
    def test_red_win_post_win_guard_and_ai(self):
        g = HexGame(4)
        for r in range(4):
            g.play(r, 1)
            if r < 3:
                g.play(r, 0)
        self.assertEqual(g.winner(), 1)
        self.assertEqual(g.legal_moves(), [])
        with self.assertRaises(ValueError):
            g.play(2, 2)
        with self.assertRaises(ValueError):
            g.best_move(playouts=5)

    def test_validation(self):
        g = HexGame(4)
        with self.assertRaises(ValueError):
            g.play(True, 0)  # type: ignore
        with self.assertRaises(ValueError):
            g.best_move(playouts=0)


if __name__ == "__main__":
    unittest.main()
