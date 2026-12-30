import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from cardinality import HyperLogLog, LogLog, LinearCounting, KMV

class TestCardinality(unittest.TestCase):
    def test_all_four_sketches_and_string_inputs_and_empty(self):
        for cls in (HyperLogLog, LogLog, LinearCounting, KMV):
            sk = cls(seed=42)
            self.assertEqual(sk.estimate(), 0.0)
            for i in range(4000):
                sk.add(f"user-{i}")
                sk.add(f"user-{i}")
            self.assertLess(abs(sk.estimate() - 4000) / 4000, 0.25)
        with self.assertRaises(ValueError):
            HyperLogLog(p=20)
        with self.assertRaises(ValueError):
            KMV(k=1)

if __name__ == "__main__":
    unittest.main()
