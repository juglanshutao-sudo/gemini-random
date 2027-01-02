import unittest
from src.oware_engine import OwareState, best_move


class TestOware(unittest.TestCase):
    def test_sowing_and_grand_slam(self):
        st = OwareState()
        nxt = st.play(best_move(st, depth=2))
        self.assertEqual(sum(nxt.pits) + sum(nxt.scores), 48)
        gs = OwareState([0, 0, 0, 0, 0, 2, 1, 1, 0, 0, 0, 0], [0, 0], turn=0).play(5)
        self.assertEqual(gs.scores[0], 0)

    def test_v2_depth_turn_bool_guards(self):
        with self.assertRaises(ValueError):
            best_move(OwareState(), depth=0)
        with self.assertRaises(ValueError):
            OwareState([4] * 12, [-1, 0], 0)
        with self.assertRaises(ValueError):
            OwareState([4] * 12, [0, 0], 2)
        with self.assertRaises(ValueError):
            OwareState().play(True)


if __name__ == "__main__":
    unittest.main()
