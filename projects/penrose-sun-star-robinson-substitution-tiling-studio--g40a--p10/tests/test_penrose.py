import unittest
from src.penrose import generate_penrose, penrose_svg, PHI


class TestPenrose(unittest.TestCase):
    def test_generation_counts_and_ratio(self):
        tris = generate_penrose(5, mode="sun")
        c0 = sum(1 for t in tris if t[0] == 0)
        c1 = sum(1 for t in tris if t[0] == 1)
        self.assertGreater(len(tris), 100)
        self.assertAlmostEqual(c1 / c0, PHI, delta=0.15)
        self.assertIn("<svg", penrose_svg(2, mode="star"))

    def test_edge_cases(self):
        self.assertEqual(len(generate_penrose(0, mode="sun")), 10)
        with self.assertRaises(ValueError):
            penrose_svg(0, radius=1e308)
        with self.assertRaises(ValueError):
            penrose_svg(0, radius=0.01)
        with self.assertRaises(ValueError):
            generate_penrose(-1)
        with self.assertRaises(ValueError):
            generate_penrose(True)


if __name__ == "__main__":
    unittest.main()
