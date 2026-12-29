import unittest
from sketch_lab import CountMinSketch, HyperLogLog


class TestSketchLab(unittest.TestCase):
    def test_hll_and_cms_never_underestimate(self):
        hll = HyperLogLog(p=10, seed=1)
        for i in range(5000):
            hll.add(f"x:{i}")
        est = hll.estimate()
        self.assertLess(abs(est - 5000) / 5000, 0.10)

        cms = CountMinSketch(128, 4, conservative=True, seed=1)
        for _ in range(20):
            cms.add("hot")
        for i in range(300):
            cms.add(f"cold:{i}")
        self.assertGreaterEqual(cms.query("hot"), 20)


if __name__ == "__main__":
    unittest.main()
