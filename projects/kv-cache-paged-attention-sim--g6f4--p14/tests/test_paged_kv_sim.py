import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from paged_kv_sim import PagedKVAllocator, run_simulation


class TestPagedKVSim(unittest.TestCase):
    def test_prefix_sharing_and_free(self):
        alloc = PagedKVAllocator(num_blocks=10, block_size=4, enable_prefix_cache=True)
        self.assertTrue(alloc.allocate_sequence(1, [1, 2, 3, 4, 5, 6]))
        self.assertTrue(alloc.allocate_sequence(2, [1, 2, 3, 4, 9, 10]))
        self.assertEqual(alloc.prefix_hits, 1)
        self.assertEqual(alloc.used_blocks(), 3)
        alloc.free_sequence(1)
        alloc.free_sequence(2)
        self.assertEqual(alloc.used_blocks(), 0)

    def test_prefix_sharing_admits_more_than_contiguous(self):
        res = run_simulation(seed=0)
        self.assertGreater(res["paged_prefix_cow"]["admitted_concurrent"], res["contiguous"]["admitted_concurrent"])


if __name__ == "__main__":
    unittest.main()
