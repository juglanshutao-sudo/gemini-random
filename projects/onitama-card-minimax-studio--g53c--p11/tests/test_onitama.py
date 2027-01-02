import unittest
from src.onitama import OnitamaState, best_move


class TestOnitama(unittest.TestCase):
    def test_initial_and_ai_move(self):
        st = OnitamaState.initial()
        self.assertIsNone(st.winner())
        mv = best_move(st, depth=2)
        self.assertIsNotNone(mv)
        nxt = st.apply(mv)
        self.assertEqual(nxt.turn, 1)
        self.assertEqual(nxt.side_card, mv[0])

    def test_depth_guard(self):
        st = OnitamaState.initial()
        with self.assertRaises(ValueError):
            best_move(st, depth=0)


if __name__ == "__main__":
    unittest.main()
