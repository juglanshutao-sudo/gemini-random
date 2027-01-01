import random, unittest
from src.nn_algos import BruteForceNN, KDTreeNN, BallTreeNN


class TestNNAlgos(unittest.TestCase):
    def test_exact_match_2d_and_8d(self):
        rng = random.Random(5204)
        for dim in (2, 8):
            pts = [tuple(rng.uniform(-10.0, 10.0) for _ in range(dim)) for _ in range(200)]
            bf, kd, bt = BruteForceNN(pts), KDTreeNN(pts), BallTreeNN(pts)
            for _ in range(20):
                q = tuple(rng.uniform(-10.0, 10.0) for _ in range(dim))
                _, d_bf, _ = bf.query(q)
                _, d_kd, _ = kd.query(q)
                _, d_bt, _ = bt.query(q)
                self.assertAlmostEqual(d_kd, d_bf, places=9)
                self.assertAlmostEqual(d_bt, d_bf, places=9)

    def test_v2_validation_guards(self):
        pts = [(0.0, 0.0), (1.0, 0.0)]
        with self.assertRaises(ValueError):
            KDTreeNN(pts, leaf_size=0)
        with self.assertRaises(ValueError):
            BallTreeNN(pts, leaf_size=-1)
        with self.assertRaises(ValueError):
            KDTreeNN([(), ()])
        kd = KDTreeNN(pts)
        with self.assertRaises(ValueError):
            kd.query((0.0, 0.0, 1.0))
        with self.assertRaises(ValueError):
            kd.query((float("nan"), 0.0))


if __name__ == "__main__":
    unittest.main()
