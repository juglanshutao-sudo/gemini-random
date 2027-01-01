import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from harmonograph_engine import sample_harmonograph, closed_period_ratio


class TestHarmonograph(unittest.TestCase):
    def test_damping_and_ratio(self):
        pts = sample_harmonograph(3.0, 2.0, math.pi / 2, 0.05, 0.05, 30.0, 500)
        self.assertEqual(len(pts), 500)
        self.assertGreater(abs(pts[0][0]), abs(pts[-1][0]))
        self.assertEqual(closed_period_ratio(6, 4), (3, 2))

    def test_r5_bool_and_float_validation(self):
        with self.assertRaises(ValueError):
            closed_period_ratio(True, 2)  # type: ignore
        with self.assertRaises(ValueError):
            closed_period_ratio(3.5, 2)  # type: ignore
        with self.assertRaises(ValueError):
            sample_harmonograph(3.0, 2.0, steps=2.5)  # type: ignore


if __name__ == "__main__":
    unittest.main()
