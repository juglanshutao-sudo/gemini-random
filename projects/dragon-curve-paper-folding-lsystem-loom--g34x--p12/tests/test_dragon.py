import unittest
from src.dragon_loom import estimate_box_dimension, generate_dragon_points, paper_fold_turns


class TestDragonLoom(unittest.TestCase):
    def test_all_four_variants_parity(self):
        for var, ord_ in (("heighway", 12), ("twindragon", 11), ("levy_c", 11), ("terdragon", 7)):
            pts = generate_dragon_points(ord_, var)
            self.assertGreater(len(pts), 10)
            dim = estimate_box_dimension(pts)
            self.assertGreater(dim, 1.0)

    def test_guards(self):
        with self.assertRaises(ValueError):
            estimate_box_dimension(generate_dragon_points(0, "heighway"))
        with self.assertRaises(ValueError):
            generate_dragon_points(14, "levy_c")


if __name__ == "__main__":
    unittest.main()
