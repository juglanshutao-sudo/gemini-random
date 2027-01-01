import math
import unittest
from src.core import numerical_arc_length, rose_properties, sample_rose


class TestRhodonea(unittest.TestCase):
    def test_circle_k1(self):
        # r = a cos(theta) is a circle of diameter a -> perimeter pi*a, area pi*a^2/4
        props = rose_properties(1, 1, a=2.0)
        self.assertEqual(props["petals"], 1)
        self.assertAlmostEqual(props["area_exact"], math.pi, places=6)
        self.assertAlmostEqual(numerical_arc_length(1, 1, a=2.0, steps=4000), 2.0 * math.pi, places=3)

    def test_even_odd_and_reduction(self):
        self.assertEqual(rose_properties(2, 1)["petals"], 4)
        self.assertEqual(rose_properties(6, 3)["petals"], 4)
        self.assertEqual(rose_properties(3, 1)["petals"], 3)
        self.assertEqual(len(sample_rose(5, 2, steps=200)), 201)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            rose_properties(0, 2)
        with self.assertRaises(ValueError):
            rose_properties(2, 1, a=float("nan"))


if __name__ == "__main__":
    unittest.main()


class TestRoseV2Regressions(unittest.TestCase):
    def test_bool_rejected(self) -> None:
        with self.assertRaises(TypeError):
            rose_properties(True, 2)
