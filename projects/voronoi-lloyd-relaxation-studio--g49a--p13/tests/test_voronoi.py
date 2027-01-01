import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from voronoi_engine import lloyd_step


class TestVoronoi(unittest.TestCase):
    def test_lloyd_energy_decreases(self):
        rng = random.Random(49)
        sites = [(rng.random(), rng.random()) for _ in range(8)]
        s1, e1 = lloyd_step(sites, grid=32)
        s2, e2 = lloyd_step(s1, grid=32)
        self.assertLessEqual(e2, e1 + 1e-6)

    def test_validation(self):
        with self.assertRaises(ValueError):
            lloyd_step([], grid=20)


if __name__ == "__main__":
    unittest.main()
