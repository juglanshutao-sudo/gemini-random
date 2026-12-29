import unittest
from collections import Counter
from hash_ring import ConsistentHashRing


class TestHashRing(unittest.TestCase):
    def test_minimal_key_remapping_on_node_add(self):
        ring = ConsistentHashRing(vnodes=128)
        for i in range(5):
            ring.add_node(f"srv-{i}")
        keys = [f"user:{i}" for i in range(2000)]
        before = {k: ring.get_node(k) for k in keys}
        ring.add_node("srv-5")
        after = {k: ring.get_node(k) for k in keys}
        moved = sum(1 for k in keys if before[k] != after[k]) / len(keys)
        self.assertLess(moved, 0.25)
        self.assertGreater(moved, 0.10)

    def test_bounded_load_cap_enforced_and_duplicate_stream(self):
        ring = ConsistentHashRing(vnodes=64)
        for i in range(4):
            ring.add_node(f"n-{i}")
        keys = [f"hot:{i}" for i in range(400)]
        mapping = ring.assign_bounded_load(keys, epsilon=0.10)
        counts = Counter(mapping.values())
        self.assertLessEqual(max(counts.values()), 110)

        # Duplicate hot-key stream preserves all 100 assignments and caps each server <= 28
        stream = ring.assign_bounded_load_stream(["viral_key"] * 100, epsilon=0.10)
        self.assertEqual(len(stream), 100)
        scounts = Counter(node for _, node in stream)
        self.assertLessEqual(max(scounts.values()), 28)

        with self.assertRaises(ValueError):
            ring.assign_bounded_load(keys, epsilon=-0.1)


if __name__ == "__main__":
    unittest.main()
