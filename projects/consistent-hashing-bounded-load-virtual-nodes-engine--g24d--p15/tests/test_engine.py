import math, unittest
from src.engine import ConsistentHashRing


class TestConsistentHashing(unittest.TestCase):
    def test_minimal_key_movement_on_node_addition(self):
        ring = ConsistentHashRing(vnodes_per_node=100)
        for i in range(8):
            ring.add_node(f"node-{i}")
        keys = [f"user:{k}" for k in range(2000)]
        before = {k: ring.get_node(k) for k in keys}
        ring.add_node("node-8")
        after = {k: ring.get_node(k) for k in keys}
        moved = sum(1 for k in keys if before[k] != after[k])
        # Expected ~ 1/9 = 11.1%
        self.assertLess(moved / len(keys), 0.16)
        self.assertGreater(moved / len(keys), 0.06)

    def test_bounded_load_enforces_ceiling(self):
        ring = ConsistentHashRing(vnodes_per_node=64, load_factor=1.25)
        for i in range(6):
            ring.add_node(f"srv-{i}")
        # Assign 600 identical-prefix hot keys
        for i in range(600):
            ring.assign(f"hot-key-{i % 3}", bounded=True)
        snap = ring.load_snapshot()
        self.assertEqual(sum(snap.values()), 600)
        self.assertLessEqual(max(snap.values()), math.ceil(1.25 * 100))


    def test_weighted_capacity_bound(self):
        ring = ConsistentHashRing(vnodes_per_node=64, load_factor=1.25)
        ring.add_node("small", weight=1)
        ring.add_node("big", weight=5)
        for i in range(600):
            ring.assign(f"k-{i}", bounded=True)
        snap = ring.load_snapshot()
        self.assertLessEqual(snap["small"], 126)
        self.assertGreater(snap["big"], snap["small"] * 3)

if __name__ == "__main__":
    unittest.main()
