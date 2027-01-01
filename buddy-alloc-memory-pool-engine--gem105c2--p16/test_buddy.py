import unittest
from buddy_allocator import BuddyAllocator


class TestBuddyAllocator(unittest.TestCase):
    def test_split_and_full_coalesce(self):
        pool = BuddyAllocator(1024, 16)
        a = pool.alloc(30, "A")  # 32B
        b = pool.alloc(64, "B")  # 64B
        c = pool.alloc(120, "C") # 128B
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertIsNotNone(c)
        ok, msg = pool.verify_invariants()
        self.assertTrue(ok, msg)
        self.assertTrue(pool.free(b))
        self.assertTrue(pool.free(a))
        self.assertTrue(pool.free(c))
        ok, msg = pool.verify_invariants()
        self.assertTrue(ok, msg)
        st = pool.stats()
        self.assertEqual(st["free_bytes"], 1024)
        self.assertEqual(st["largest_free_block"], 1024)
        self.assertEqual(st["active_allocations"], 0)

    def test_oom_and_invalid(self):
        pool = BuddyAllocator(256, 32)
        p1 = pool.alloc(128)
        p2 = pool.alloc(128)
        self.assertIsNotNone(p1)
        self.assertIsNotNone(p2)
        self.assertIsNone(pool.alloc(32))
        self.assertIsNone(pool.alloc(512))
        self.assertFalse(pool.free(999))
        self.assertTrue(pool.free(p1))
        self.assertFalse(pool.free(p1))  # double-free rejected
        with self.assertRaises(ValueError):
            pool.alloc(0)
        with self.assertRaises(ValueError):
            pool.alloc(-8)
        with self.assertRaises(ValueError):
            BuddyAllocator(300, 16)

    def test_exact_total_and_single_block_pool(self):
        pool = BuddyAllocator(64, 64)
        p = pool.alloc(64)
        self.assertEqual(p, 0)
        self.assertIsNone(pool.alloc(1))
        ok, msg = pool.verify_invariants()
        self.assertTrue(ok, msg)
        self.assertTrue(pool.free(p))
        ok, msg = pool.verify_invariants()
        self.assertTrue(ok, msg)

    def test_fragmentation_metrics(self):
        pool = BuddyAllocator(512, 16)
        p1 = pool.alloc(17) # 32B -> internal frag 15/32
        p2 = pool.alloc(17) # 32B
        p3 = pool.alloc(17) # 32B
        pool.free(p2)
        st = pool.stats()
        self.assertAlmostEqual(st["internal_frag_ratio"], 30 / 64, places=4)
        self.assertGreater(st["external_frag_ratio"], 0.0)
        ok, msg = pool.verify_invariants()
        self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
