import sys, pathlib, random, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from indexes import BPlusTree, SkipList, AdaptiveRadixTree


class TestIndexesV2(unittest.TestCase):
    def test_exact_equivalence_and_overwrites(self):
        rng = random.Random(123)
        keys = rng.sample(range(0, 50000), 400)
        structs = [BPlusTree(order=16), SkipList(seed=1), AdaptiveRadixTree()]
        for s in structs:
            for k in keys:
                s.insert(k, k * 2)
            s.insert(keys[0], 999999)
        for s in structs:
            self.assertEqual(s.get(keys[0]), 999999)
            self.assertEqual(s.range_scan(20000, 10000), [])
            self.assertIsNone(s.get(9999999))
        expected = sorted((k, 999999 if k == keys[0] else k * 2) for k in keys if 10000 <= k <= 25000)
        for s in structs:
            self.assertEqual(s.range_scan(10000, 25000), expected)

    def test_validation_guards(self):
        with self.assertRaises(ValueError):
            BPlusTree(order=1)
        art = AdaptiveRadixTree()
        with self.assertRaises(ValueError):
            art.insert(-5, 1)
        with self.assertRaises(ValueError):
            art.insert(1 << 64, 1)
        art.insert(0, 10)
        art.insert((1 << 64) - 1, 20)
        self.assertEqual(art.get(0), 10)
        self.assertEqual(art.get((1 << 64) - 1), 20)


if __name__ == "__main__":
    unittest.main()
