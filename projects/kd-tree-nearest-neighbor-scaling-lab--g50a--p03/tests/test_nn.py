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


if __name__ == "__main__":
    unittest.main()
