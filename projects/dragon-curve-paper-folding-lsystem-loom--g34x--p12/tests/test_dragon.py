import unittest
from src.dragon_loom import estimate_box_dimension, generate_dragon_points, paper_fold_turns


class TestDragonLoom(unittest.TestCase):
    def test_fold_turn_count_and_symmetry(self):
        for order in range(1, 8):
            t = paper_fold_turns(order)
            self.assertEqual(len(t), (1 << order) - 1)
            mid = len(t) // 2
            self.assertEqual(t[mid], 1)

    def test_box_dimension_reasonable(self):
        pts = generate_dragon_points(12, "heighway", 90.0)
        self.assertEqual(len(pts), (1 << 12) + 1)
        dim = estimate_box_dimension(pts)
        self.assertGreater(dim, 1.3)
        self.assertLess(dim, 2.05)


if __name__ == "__main__":
    unittest.main()
