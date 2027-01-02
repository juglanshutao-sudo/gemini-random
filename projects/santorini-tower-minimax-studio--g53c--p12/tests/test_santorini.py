import unittest
from src.santorini import SantoriniState, best_move


class TestSantorini(unittest.TestCase):
    def test_move_and_build(self):
        st = SantoriniState.initial()
        mv = best_move(st, depth=2)
        self.assertIsNotNone(mv)
        nxt = st.apply(mv)
        self.assertEqual(nxt.turn, 1)
        total_blocks = sum(sum(row) for row in nxt.levels)
        self.assertEqual(total_blocks, 1)

    def test_depth_guard(self):
        with self.assertRaises(ValueError):
            best_move(SantoriniState.initial(), depth=0)


if __name__ == "__main__":
    unittest.main()
