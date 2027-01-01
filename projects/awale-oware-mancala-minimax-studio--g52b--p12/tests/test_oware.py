import unittest
from src.oware_engine import OwareState, best_move


class TestOware(unittest.TestCase):
    def test_sowing_and_capture_conservation(self):
        st = OwareState()
        m = best_move(st, depth=2)
        nxt = st.play(m)
        self.assertEqual(sum(nxt.pits) + sum(nxt.scores), 48)

    def test_grand_slam_forfeits_capture(self):
        # P0 sows pit 5 with 2 seeds landing on pits 6 and 7 (each becomes 2, all opponent pits)
        st = OwareState([0, 0, 0, 0, 0, 2, 1, 1, 0, 0, 0, 0], [0, 0], turn=0)
        nxt = st.play(5)
        self.assertEqual(nxt.scores[0], 0)
        self.assertEqual(sum(nxt.pits[6:12]), 4)


if __name__ == "__main__":
    unittest.main()
