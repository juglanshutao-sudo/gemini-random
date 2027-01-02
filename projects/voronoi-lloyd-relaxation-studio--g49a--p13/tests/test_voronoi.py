import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from voronoi_engine import lloyd_step


class TestVoronoi(unittest.TestCase):
    def test_lloyd_energy_decreases_l2_and_l1(self):
        rng = random.Random(49)
        sites = [(rng.random(), rng.random()) for _ in range(8)]
        for metric in ("euclidean", "manhattan"):
            s1, e1 = lloyd_step(sites, grid=32, metric=metric)
            s2, e2 = lloyd_step(s1, grid=32, metric=metric)
            self.assertLessEqual(e2, e1 + 1e-6)

    def test_r5_validation(self):
        with self.assertRaises(ValueError):
            lloyd_step([(float("nan"), 0.5)], grid=10)
        with self.assertRaises(ValueError):
            lloyd_step([(0.5, 0.5)], grid=True)  # type: ignore


if __name__ == "__main__":
    unittest.main()
