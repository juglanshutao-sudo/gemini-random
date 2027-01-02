import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from alias_sampling_lab import VoseAliasSampler, BisectCDFSampler, RejectionSampler, total_variation_distance


class TestAliasSamplingLab(unittest.TestCase):
    def test_distribution_accuracy_tvd(self):
        weights = [0.5, 1.5, 3.0, 10.0, 2.0, 0.25, 0.75, 2.0]
        for cls in (VoseAliasSampler, BisectCDFSampler, RejectionSampler):
            s = cls(weights).sample_many(20_000, random.Random(7))
            tvd = total_variation_distance(weights, s)
            self.assertLess(tvd, 0.02, msg=cls.__name__)

    def test_invalid_weights_raises(self):
        with self.assertRaises(ValueError):
            VoseAliasSampler([])


if __name__ == "__main__":
    unittest.main()
