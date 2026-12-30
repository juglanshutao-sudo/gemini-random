import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from dtw import dtw_distance, lb_keogh

class TestDTW(unittest.TestCase):
    def test_lb_keogh_lower_bound_and_phase_shift(self):
        s1 = [math.sin(i * 0.25) for i in range(30)]
        s2 = [math.sin((i + 2) * 0.25) for i in range(30)]
        dist, path = dtw_distance(s1, s2, window=4)
        lb = lb_keogh(s1, s2, radius=4)
        self.assertLessEqual(lb, dist + 1e-9)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (29, 29))

if __name__ == "__main__":
    unittest.main()
