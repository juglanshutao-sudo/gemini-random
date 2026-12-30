import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from phyllotaxis import GOLDEN_ANGLE_DEG, detect_parastichy_pair, packing_uniformity_cv, export_svg


class TestPhyllotaxis(unittest.TestCase):
    def test_golden_angle_produces_fibonacci_parastichy_pair(self):
        fibs = {1, 2, 3, 5, 8, 13, 21, 34, 55}
        a, b = detect_parastichy_pair(400, GOLDEN_ANGLE_DEG)
        self.assertIn(a, fibs)
        self.assertIn(b, fibs)

    def test_golden_angle_more_uniform_than_rational_angle(self):
        cv_gold = packing_uniformity_cv(300, GOLDEN_ANGLE_DEG)
        cv_rat = packing_uniformity_cv(300, 135.0)
        self.assertLess(cv_gold, cv_rat)

    def test_svg_export(self):
        svg = export_svg(40)
        self.assertIn("<svg", svg)
        self.assertIn("<circle", svg)


    def test_large_n_and_invalid_n_guard(self):
        self.assertEqual(detect_parastichy_pair(1000, GOLDEN_ANGLE_DEG), (55, 89))
        with self.assertRaises(ValueError):
            detect_parastichy_pair(0)


if __name__ == "__main__":
    unittest.main()
