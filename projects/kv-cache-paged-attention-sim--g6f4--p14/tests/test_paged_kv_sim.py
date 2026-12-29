import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from paged_kv_sim import PagedKVAllocator, run_simulation


class TestPagedKVSim(unittest.TestCase):
    def test_cow_fork_oom_rollback_and_duplicate_guard(self):
        alloc = PagedKVAllocator(num_blocks=3, block_size=4, enable_prefix_cache=True)
        self.assertTrue(alloc.allocate_sequence(1, [1, 2, 3, 4, 5]))  # 2 blocks
        with self.assertRaises(ValueError):
            alloc.allocate_sequence(1, [1, 2])
        # OOM rollback must not leave stale prefix_hits
        self.assertFalse(alloc.allocate_sequence(2, [1, 2, 3, 4, 9, 10, 11, 12, 13]))
        self.assertEqual(alloc.prefix_hits, 0)
        # Fork + append triggers CoW on shared partial block
        alloc.fork_sequence(1, 3)
        self.assertTrue(alloc.append_token(3))
        self.assertEqual(alloc.cow_copies, 1)
        self.assertEqual(alloc.used_blocks(), 3)

    def test_simulation_reports_cow(self):
        res = run_simulation(seed=0)
        self.assertEqual(res["beam_fork_cow_demo"]["cow_copies"], 1)


if __name__ == "__main__":
    unittest.main()
