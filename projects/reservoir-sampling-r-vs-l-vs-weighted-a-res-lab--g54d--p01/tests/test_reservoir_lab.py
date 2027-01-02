import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from reservoir_lab import algorithm_r, algorithm_l, weighted_a_res, chi_squared_uniformity


class TestReservoirLab(unittest.TestCase):
    def test_exact_sample_size_and_uniqueness(self):
        for fn in (algorithm_r, algorithm_l):
            res = fn(10_000, 50, random.Random(123))
            self.assertEqual(len(res.sample), 50)
            self.assertEqual(len(set(res.sample)), 50)
            self.assertTrue(all(0 <= x < 10_000 for x in res.sample))

    def test_algorithm_l_dramatically_fewer_rng_calls(self):
        r = algorithm_r(100_000, 32, random.Random(1))
        l = algorithm_l(100_000, 32, random.Random(1))
        self.assertLess(l.rng_calls * 50, r.rng_calls)

    def test_uniformity_chi_squared_reasonable(self):
        chi_r = chi_squared_uniformity(algorithm_r, n=50, k=10, trials=1000, seed=9)
        chi_l = chi_squared_uniformity(algorithm_l, n=50, k=10, trials=1000, seed=9)
        self.assertLess(chi_r, 120.0)
        self.assertLess(chi_l, 120.0)

    def test_weighted_a_res_favors_heavy_items(self):
        weights = [100.0] * 5 + [1.0] * 95
        heavy_hits = 0
        rng = random.Random(42)
        for _ in range(200):
            s = weighted_a_res(weights, 5, rng).sample
            heavy_hits += sum(1 for x in s if x < 5)
        self.assertGreater(heavy_hits / 200.0, 3.8)


if __name__ == "__main__":
    unittest.main()
