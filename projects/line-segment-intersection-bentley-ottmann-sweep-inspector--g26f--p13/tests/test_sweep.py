import random
import unittest
from src.sweep import Segment, bentley_ottmann, brute_force_intersections


class TestBentleyOttmannV2(unittest.TestCase):
    def _assert_matches_bf(self, segs):
        bo, _ = bentley_ottmann(segs)
        bf = brute_force_intersections(segs)
        self.assertEqual([(r[2], r[3]) for r in bo], [(r[2], r[3]) for r in bf])
        for a, b in zip(bo, bf):
            self.assertAlmostEqual(a[0], b[0], places=5)
            self.assertAlmostEqual(a[1], b[1], places=5)

    def test_general_position_random(self):
        rng = random.Random(2613)
        segs = [Segment(i, rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)) for i in range(25)]
        self._assert_matches_bf(segs)

    def test_degeneracies_vertical_multiway_endpoints_collinear(self):
        # Vertical crossing 3 diagonals
        self._assert_matches_bf([
            Segment(0, 5, 0, 5, 10),
            Segment(1, 0, 1, 10, 1),
            Segment(2, 0, 5, 10, 5),
            Segment(3, 0, 9, 10, 9),
        ])
        # 4-way simultaneous crossing at (5, 5)
        self._assert_matches_bf([
            Segment(0, 0, 0, 10, 10),
            Segment(1, 0, 10, 10, 0),
            Segment(2, 0, 5, 10, 5),
            Segment(3, 2, 0, 8, 10),
        ])
        # Collinear overlap
        bo, _ = bentley_ottmann([Segment(0, 0, 0, 10, 10), Segment(1, 5, 5, 15, 15)])
        self.assertEqual(len(bo), 1)


if __name__ == "__main__":
    unittest.main()
