import os, random, statistics, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from gaussian_rng_lab import box_muller, marsaglia_polar, ZigguratNormal, ks_statistic_standard_normal


class TestGaussianRNGLab(unittest.TestCase):
    def test_moments_and_ks_all_three(self):
        zig = ZigguratNormal(128)
        for name, samples in [
            ("bm", box_muller(15_000, random.Random(1))[0]),
            ("mp", marsaglia_polar(15_000, random.Random(2))[0]),
            ("zg", zig.sample(15_000, random.Random(3))[0]),
        ]:
            self.assertEqual(len(samples), 15_000)
            self.assertAlmostEqual(statistics.mean(samples), 0.0, delta=0.05)
            self.assertAlmostEqual(statistics.stdev(samples), 1.0, delta=0.05)
            self.assertLess(ks_statistic_standard_normal(samples), 0.025, msg=name)

    def test_ziggurat_fast_path_rate_high(self):
        zig = ZigguratNormal(128)
        _, _, hits = zig.sample(10_000, random.Random(42))
        self.assertGreater(hits / 10_000.0, 0.96)


if __name__ == "__main__":
    unittest.main()
