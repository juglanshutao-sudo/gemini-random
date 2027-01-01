import math
import unittest

from src.core import hypocycloid_properties, numerical_arc_length


class TestHypocycloid(unittest.TestCase):
    def test_astroid_and_deltoid_exact_arc_length(self) -> None:
        # Astroid (p=4, q=1, R=1): exact arc length = 6, area = 3*pi/8
        ast = hypocycloid_properties(4, 1, 1.0)
        self.assertEqual(ast["cusps"], 4)
        self.assertAlmostEqual(ast["arc_length_exact"], 6.0, places=12)
        self.assertAlmostEqual(ast["area_simple"], 3.0 * math.pi / 8.0, places=12)
        self.assertAlmostEqual(numerical_arc_length(4, 1, 1.0), 6.0, places=3)
        # Deltoid (p=3, q=1, R=1): exact arc length = 16/3
        delt = hypocycloid_properties(3, 1, 1.0)
        self.assertAlmostEqual(delt["arc_length_exact"], 16.0 / 3.0, places=12)
        self.assertAlmostEqual(numerical_arc_length(3, 1, 1.0), 16.0 / 3.0, places=3)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            hypocycloid_properties(3, 3)
        with self.assertRaises(ValueError):
            hypocycloid_properties(True, 1)


if __name__ == "__main__":
    unittest.main()
