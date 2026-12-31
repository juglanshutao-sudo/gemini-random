import unittest
from src.penrose import generate_penrose, penrose_svg, PHI


class TestPenrose(unittest.TestCase):
    def test_golden_ratio_tile_growth_and_svg(self):
        t4 = generate_penrose(4)
        n0 = sum(1 for c, *_ in t4 if c == 0)
        n1 = sum(1 for c, *_ in t4 if c == 1)
        self.assertAlmostEqual(n1 / n0, PHI, delta=0.15)
        svg = penrose_svg(2)
        self.assertIn("<svg", svg)
        self.assertIn("<polygon", svg)


if __name__ == "__main__":
    unittest.main()
