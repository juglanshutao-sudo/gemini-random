import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from filters import StandardBloomFilter, CountingBloomFilter, CuckooFilter, Xor8Filter


class TestProbabilisticFilters(unittest.TestCase):
    def test_zero_false_negatives_all_filters(self):
        keys = [f"k-{i}".encode() for i in range(600)]
        bf = StandardBloomFilter(600, 0.005)
        cbf = CountingBloomFilter(600, 0.005)
        cf = CuckooFilter(600)
        for k in keys:
            bf.add(k)
            cbf.add(k)
            self.assertTrue(cf.add(k))
        xf = Xor8Filter(keys + keys[:20])  # verify duplicate handling
        for k in keys:
            self.assertTrue(bf.contains(k))
            self.assertTrue(cbf.contains(k))
            self.assertTrue(cf.contains(k))
            self.assertTrue(xf.contains(k))

    def test_xor8_smaller_than_bloom_at_5k(self):
        res = json.loads((Path(__file__).resolve().parent.parent / "results" / "metrics.json").read_text())
        r5k = {r["filter"]: r for r in res["results"] if r["n"] == 5000}
        self.assertLess(r5k["Xor8Static"]["bits_per_key"], r5k["StandardBloom"]["bits_per_key"])
        self.assertEqual(r5k["Xor8Static"]["false_negatives"], 0)

    def test_cuckoo_and_counting_delete(self):
        cf = CuckooFilter(200)
        cbf = CountingBloomFilter(200, 0.01)
        k = b"delete-me"
        cf.add(k)
        cbf.add(k)
        self.assertTrue(cf.delete(k))
        self.assertTrue(cbf.delete(k))
        self.assertFalse(cf.contains(k))
        self.assertFalse(cbf.contains(k))


if __name__ == "__main__":
    unittest.main()
