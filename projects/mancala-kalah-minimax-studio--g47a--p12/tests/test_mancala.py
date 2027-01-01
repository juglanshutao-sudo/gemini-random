import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from mancala_engine import KalahState


class TestMancala(unittest.TestCase):
    def test_extra_turn_and_capture(self):
        st = KalahState()
        # Opening pit 2 has 4 stones -> lands in store 6 -> extra turn
        self.assertTrue(st.apply_move(2))
        self.assertEqual(st.turn, 0)
        self.assertEqual(st.pits[6], 1)

        # Capture test: pit 0 has 1 stone, pit 1 is empty, opp pit 11 has 5 stones
        cap = KalahState([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 5, 1, 0], turn=0)
        self.assertFalse(cap.apply_move(0))
        self.assertEqual(cap.pits[6], 6)
        self.assertEqual(cap.pits[11], 0)

    def test_minimax_returns_legal_move(self):
        st = KalahState()
        pit, _ = st.best_move(depth=4)
        self.assertIn(pit, st.legal_moves())


if __name__ == "__main__":
    unittest.main()
