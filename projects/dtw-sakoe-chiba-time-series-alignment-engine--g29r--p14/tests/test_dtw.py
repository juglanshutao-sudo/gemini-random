import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from dtw import dtw_distance, lb_keogh


class TestDTW(unittest.TestCase):
    def test_lb_keogh_unequal_and_strict_guards(self):
        s1 = [math.sin(0.2 * i) for i in range(40)]
        s2 = [math.sin(0.2 * (i + 2)) for i in range(40)]
        dist, path = dtw_distance(s1, s2, window=4)
        lb = lb_keogh(s1, s2, radius=4)
        self.assertLessEqual(lb, dist + 1e-12)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (39, 39))
        # Unequal lengths with feasible vs infeasible window
        d_un, _ = dtw_distance([0, 1, 2, 3, 4], [0, 2, 4], window=2)
        self.assertGreaterEqual(d_un, 0.0)
        with self.assertRaises(ValueError):
            dtw_distance([0, 1, 2, 3, 4], [0, 2, 4], window=0)
        with self.assertRaises(ValueError):
            dtw_distance([1, 2], [1, 2], window=-0.5)
        with self.assertRaises(ValueError):
            lb_keogh([1.0, float("nan")], [1.0, 2.0], radius=1)


if __name__ == "__main__":
    unittest.main()
