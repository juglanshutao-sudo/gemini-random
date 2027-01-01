import math
import unittest

from src.core import hypocycloid_properties, numerical_arc_length, sample_hypocycloid


class TestHypocycloid(unittest.TestCase):
    def test_deltoid_and_astroid_exact_metrics(self) -> None:
        m3 = hypocycloid_properties(3, 1, 1.0)
        self.assertAlmostEqual(float(m3["arc_length_exact"]), 16.0 / 3.0, places=9)
        self.assertAlmostEqual(float(m3["area_simple"]), (2.0 / 9.0) * math.pi, places=9)
        self.assertAlmostEqual(numerical_arc_length(3, 1, 1.0, 2000), float(m3["arc_length_exact"]), places=4)

        m4 = hypocycloid_properties(4, 1, 1.0)
        self.assertAlmostEqual(float(m4["arc_length_exact"]), 6.0, places=9)
        self.assertAlmostEqual(float(m4["area_simple"]), (3.0 / 8.0) * math.pi, places=9)
        self.assertAlmostEqual(numerical_arc_length(4, 1, 1.0, 2000), float(m4["arc_length_exact"]), places=4)

    def test_tusi_couple_and_non_simple_closure(self) -> None:
        m2 = hypocycloid_properties(2, 1, 1.0)
        self.assertAlmostEqual(float(m2["arc_length_exact"]), 4.0, places=9)
        self.assertAlmostEqual(float(m2["area_simple"]), 0.0, places=9)
        m52 = hypocycloid_properties(5, 2, 1.0)
        self.assertTrue(math.isnan(float(m52["area_simple"])))
        pts = sample_hypocycloid(5, 2, 1.0, 400)
        self.assertAlmostEqual(pts[0][0], pts[-1][0], places=9)
        self.assertAlmostEqual(pts[0][1], pts[-1][1], places=9)

    def test_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            hypocycloid_properties(3, 1, -1.0)
        with self.assertRaises(ValueError):
            hypocycloid_properties(2, 2, 1.0)


if __name__ == "__main__":
    unittest.main()
