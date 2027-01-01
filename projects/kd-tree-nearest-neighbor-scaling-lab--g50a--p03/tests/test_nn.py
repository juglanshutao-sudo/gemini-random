import random
import unittest
from src.nn_algos import BruteForceNN, KDTreeNN, BallTreeNN, UniformGrid2DNN


class TestNNAlgos(unittest.TestCase):
    def test_2d_exact_agreement(self):
        rng = random.Random(503)
        pts = [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(150)]
        queries = [(rng.uniform(-12, 12), rng.uniform(-12, 12)) for _ in range(40)]
        bf = BruteForceNN(pts)
        kd = KDTreeNN(pts)
        bt = BallTreeNN(pts)
        gr = UniformGrid2DNN(pts)
        for q in queries:
            _, d_ref = bf.query(q)
            self.assertAlmostEqual(kd.query(q)[1], d_ref, places=10)
            self.assertAlmostEqual(bt.query(q)[1], d_ref, places=10)
            self.assertAlmostEqual(gr.query(q)[1], d_ref, places=10)

    def test_12d_exact_agreement(self):
        rng = random.Random(504)
        pts = [tuple(rng.uniform(0, 1) for _ in range(12)) for _ in range(120)]
        queries = [tuple(rng.uniform(0, 1) for _ in range(12)) for _ in range(25)]
        bf = BruteForceNN(pts)
        kd = KDTreeNN(pts)
        bt = BallTreeNN(pts)
        for q in queries:
            _, d_ref = bf.query(q)
            self.assertAlmostEqual(kd.query(q)[1], d_ref, places=10)
            self.assertAlmostEqual(bt.query(q)[1], d_ref, places=10)


    def test_v2_outside_bbox_exact_and_query_validation(self):
        rng = random.Random(999)
        pts = [(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(45)]
        bf, gr = BruteForceNN(pts), UniformGrid2DNN(pts)
        for _ in range(100):
            q = (rng.uniform(-40, 50), rng.uniform(-40, 50))
            self.assertAlmostEqual(gr.query(q)[1], bf.query(q)[1], places=10)
        for cls in (BruteForceNN, KDTreeNN, BallTreeNN, UniformGrid2DNN):
            idx = cls(pts)
            with self.assertRaises(ValueError):
                idx.query((float("nan"), 0.0))
            with self.assertRaises(ValueError):
                idx.query((0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
