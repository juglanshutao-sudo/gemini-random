import math, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from epicycloid_engine import caustic_chords, epicycloid_curve, epicycloid_point, exact_cusp_metrics


class TestEpicycloid(unittest.TestCase):
    def test_cardioid_start_cusp(self):
        x, y = epicycloid_point(1.0, 1.0, 0.0)
        self.assertAlmostEqual(x, 1.0, places=9)
        self.assertAlmostEqual(y, 0.0, places=9)

    def test_arc_length_matches_numerical(self):
        pts = epicycloid_curve(2.0, 1.0, samples=4000, turns=1)
        num_len = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        exact = exact_cusp_metrics(2, 1.0)["arc_length"]
        self.assertAlmostEqual(num_len, exact, delta=0.05)

    def test_caustic_chords_count(self):
        self.assertEqual(len(caustic_chords(64, 3.0, 10.0)), 64)


if __name__ == "__main__":
    unittest.main()
