import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bplus_tree import BPlusTree


class TestBPlusTree(unittest.TestCase):
    def test_fuzz_insert_and_range_scan(self):
        rng = random.Random(2026)
        tree = BPlusTree(order=5)
        ref = {}
        for _ in range(300):
            k = rng.randint(0, 500)
            v = f"v{k}"
            tree.put(k, v)
            ref[k] = v
        self.assertTrue(tree.check_invariants())
        for k, v in ref.items():
            self.assertEqual(tree.get(k), v)
        expected_range = sorted((k, v) for k, v in ref.items() if 100 <= k <= 250)
        self.assertEqual(tree.range_scan(100, 250), expected_range)


if __name__ == "__main__":
    unittest.main()
