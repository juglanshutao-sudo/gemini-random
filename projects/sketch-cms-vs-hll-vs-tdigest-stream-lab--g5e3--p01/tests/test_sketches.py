import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from stream_sketches import CountMinSketch, SpaceSaving, HyperLogLog, TDigest, ReservoirSampler


class TestStreamSketchesV2(unittest.TestCase):
    def test_cms_never_underestimates_and_cu_tighter(self):
        cms = CountMinSketch(64, 4, conservative=False)
        cu = CountMinSketch(64, 4, conservative=True)
        counts = {}
        for i in range(500):
            k = i % 120
            counts[k] = counts.get(k, 0) + 1
            cms.update(k)
            cu.update(k)
        for k, true_c in counts.items():
            self.assertGreaterEqual(cms.query(k), true_c)
            self.assertGreaterEqual(cu.query(k), true_c)
            self.assertLessEqual(cu.query(k), cms.query(k))

    def test_space_saving_bounded_heap_and_metwally_invariant(self):
        ss = SpaceSaving(16)
        exact = {}
        for i in range(1000):
            k = 0 if i % 3 == 0 else (i % 80)
            exact[k] = exact.get(k, 0) + 1
            ss.update(k)
        self.assertLessEqual(len(ss._heap), 32)
        for k, c in ss.counts.items():
            self.assertLessEqual(c - ss.errors[k], exact[k])
            self.assertGreaterEqual(c, exact[k])
        # Zero-count update must be a no-op
        before = dict(ss.counts)
        ss.update(999999, count=0)
        self.assertEqual(ss.counts, before)

    def test_tdigest_min_max_and_nan_guard(self):
        td = TDigest(compression=50, buffer_limit=32)
        with self.assertRaises(ValueError):
            td.add(float("nan"))
        for i in range(1, 501):
            td.add(float(i))
        self.assertAlmostEqual(td.quantile(0.0), 1.0, delta=0.5)
        self.assertAlmostEqual(td.quantile(1.0), 500.0, delta=0.5)
        self.assertLess(td.quantile(0.5), td.quantile(0.99))

    def test_reservoir_validation(self):
        rs = ReservoirSampler(50, seed=1)
        for i in range(200):
            rs.add(float(i))
        with self.assertRaises(ValueError):
            rs.quantile(1.5)


if __name__ == "__main__":
    unittest.main()
