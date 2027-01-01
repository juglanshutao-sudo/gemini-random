import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from connect4_engine import ConnectFourBoard


class TestConnectFour(unittest.TestCase):
    def test_vertical_win_and_block(self):
        b = ConnectFourBoard()
        for _ in range(3):
            self.assertFalse(b.play(0))
            self.assertFalse(b.play(1))
        # Current player can win immediately in col 0
        col, score = b.best_move(depth=3)
        self.assertEqual(col, 0)
        self.assertGreater(score, 5000)
        self.assertTrue(b.play(0))

    def test_blocks_opponent_immediate_threat(self):
        b = ConnectFourBoard()
        b.play(0); b.play(6)
        b.play(1); b.play(6)
        b.play(2)  # Player 1 threatens col 3 uniquely
        col, _ = b.best_move(depth=3)
        self.assertEqual(col, 3)


if __name__ == "__main__":
    unittest.main()
