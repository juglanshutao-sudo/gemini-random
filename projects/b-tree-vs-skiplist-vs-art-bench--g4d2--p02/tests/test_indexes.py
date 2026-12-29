import sys, pathlib, random, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from indexes import BPlusTree, SkipList, AdaptiveRadixTree


class TestIndexes(unittest.TestCase):
    def test_exact_equivalence(self):
        rng = random.Random(123)
        keys = rng.sample(range(0, 50000), 400)
        structs = [BPlusTree(order=16), SkipList(seed=1), AdaptiveRadixTree()]
        for s in structs:
            for k in keys:
                s.insert(k, k * 2)
        for k in keys:
            for s in structs:
                self.assertEqual(s.get(k), k * 2)
        self.assertIsNone(structs[0].get(999999))
        self.assertIsNone(structs[1].get(999999))
        self.assertIsNone(structs[2].get(999999))

        expected = sorted((k, k * 2) for k in keys if 10000 <= k <= 25000)
        for s in structs:
            self.assertEqual(s.range_scan(10000, 25000), expected)


if __name__ == "__main__":
    unittest.main()
