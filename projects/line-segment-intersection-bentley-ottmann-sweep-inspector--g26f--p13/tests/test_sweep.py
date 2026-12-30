import random
import unittest
from src.sweep import Segment, bentley_ottmann, brute_force_intersections


class TestBentleyOttmann(unittest.TestCase):
    def test_matches_brute_force_on_random_general_position_segments(self):
        rng = random.Random(2613)
        segs = [
            Segment(i, rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100))
            for i in range(25)
        ]
        bo, trace = bentley_ottmann(segs)
        bf = brute_force_intersections(segs)
        self.assertEqual([(r[2], r[3]) for r in bo], [(r[2], r[3]) for r in bf])
        for a, b in zip(bo, bf):
            self.assertAlmostEqual(a[0], b[0], places=6)
            self.assertAlmostEqual(a[1], b[1], places=6)
        self.assertGreater(len(trace), len(segs))


if __name__ == "__main__":
    unittest.main()
