#!/usr/bin/env python3
"""
P16: B+ Tree Leaf-Linked Range Index Engine
Batch: 20270101-gem-78a3 (gem78a3)
Supports configurable order M >= 3, insert/upsert, point lookup, leaf-linked range_query(lo, hi),
invariant verification, 3,000-step differential fuzzing against dict, and 5,000-key range benchmark.
"""
import bisect
import random
import time


class BPlusNode:
    __slots__ = ("leaf", "keys", "children", "values", "next_leaf")

    def __init__(self, leaf: bool):
        self.leaf = leaf
        self.keys = []
        self.children = [] if not leaf else None
        self.values = [] if leaf else None
        self.next_leaf = None


class BPlusTree:
    def __init__(self, order: int = 8):
        if order < 3:
            raise ValueError("B+ Tree order must be >= 3")
        self.order = order
        self.root = BPlusNode(leaf=True)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def _find_leaf(self, key):
        node = self.root
        while not node.leaf:
            idx = bisect.bisect_right(node.keys, key)
            node = node.children[idx]
        return node

    def get(self, key, default=None):
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            return leaf.values[idx]
        return default

    def put(self, key, value):
        res = self._insert(self.root, key, value)
        if res is not None:
            sep_key, right_node = res
            new_root = BPlusNode(leaf=False)
            new_root.keys = [sep_key]
            new_root.children = [self.root, right_node]
            self.root = new_root

    def _insert(self, node: BPlusNode, key, value):
        if node.leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.values[idx] = value
                return None
            node.keys.insert(idx, key)
            node.values.insert(idx, value)
            self._size += 1
            if len(node.keys) < self.order:
                return None
            mid = len(node.keys) // 2
            right = BPlusNode(leaf=True)
            right.keys = node.keys[mid:]
            right.values = node.values[mid:]
            node.keys = node.keys[:mid]
            node.values = node.values[:mid]
            right.next_leaf = node.next_leaf
            node.next_leaf = right
            return right.keys[0], right
        else:
            idx = bisect.bisect_right(node.keys, key)
            res = self._insert(node.children[idx], key, value)
            if res is None:
                return None
            sep_key, right_child = res
            node.keys.insert(idx, sep_key)
            node.children.insert(idx + 1, right_child)
            if len(node.keys) < self.order:
                return None
            mid = len(node.keys) // 2
            up_key = node.keys[mid]
            right = BPlusNode(leaf=False)
            right.keys = node.keys[mid + 1:]
            right.children = node.children[mid + 1:]
            node.keys = node.keys[:mid]
            node.children = node.children[:mid + 1]
            return up_key, right

    def range_query(self, lo, hi):
        """Return list of (key, value) with lo <= key <= hi via O(log N + K) leaf-chain scan."""
        if lo > hi:
            return []
        leaf = self._find_leaf(lo)
        out = []
        idx = bisect.bisect_left(leaf.keys, lo)
        while leaf is not None:
            while idx < len(leaf.keys):
                k = leaf.keys[idx]
                if k > hi:
                    return out
                out.append((k, leaf.values[idx]))
                idx += 1
            leaf = leaf.next_leaf
            idx = 0
        return out

    def verify_invariants(self):
        """Verify B+ tree sorted keys, uniform leaf depth, capacity bounds, and leaf chain completeness."""
        leaf_depths = set()

        def dfs(node, depth, lo_bound, hi_bound):
            assert len(node.keys) < self.order, f"Node overflow: {len(node.keys)}"
            for i in range(len(node.keys) - 1):
                assert node.keys[i] < node.keys[i + 1], "Unsorted keys"
            if lo_bound is not None and node.keys:
                assert node.keys[0] >= lo_bound
            if hi_bound is not None and node.keys:
                assert node.keys[-1] < hi_bound
            if node.leaf:
                leaf_depths.add(depth)
                assert len(node.keys) == len(node.values)
            else:
                assert len(node.children) == len(node.keys) + 1
                for i, ch in enumerate(node.children):
                    c_lo = lo_bound if i == 0 else node.keys[i - 1]
                    c_hi = hi_bound if i == len(node.keys) else node.keys[i]
                    dfs(ch, depth + 1, c_lo, c_hi)

        dfs(self.root, 0, None, None)
        assert len(leaf_depths) == 1, f"Non-uniform leaf depths: {leaf_depths}"
        # Walk leaf chain from leftmost leaf
        cur = self.root
        while not cur.leaf:
            cur = cur.children[0]
        cnt = 0
        prev_k = None
        while cur is not None:
            for k in cur.keys:
                if prev_k is not None:
                    assert prev_k < k
                prev_k = k
                cnt += 1
            cur = cur.next_leaf
        assert cnt == self._size, f"Leaf chain count {cnt} != size {self._size}"


def self_test():
    rng = random.Random(78016)
    tree = BPlusTree(order=6)
    ref = {}
    for step in range(3000):
        op = rng.random()
        if op < 0.65:
            k = rng.randint(0, 1200)
            v = step
            tree.put(k, v)
            ref[k] = v
        elif op < 0.85:
            k = rng.randint(0, 1200)
            assert tree.get(k) == ref.get(k)
        else:
            a = rng.randint(0, 1200)
            b = a + rng.randint(0, 150)
            got = tree.range_query(a, b)
            exp = sorted((k, v) for k, v in ref.items() if a <= k <= b)
            assert got == exp, f"Range mismatch on [{a}, {b}]"
    tree.verify_invariants()
    assert len(tree) == len(ref)

    # Benchmark 5,000 inserts + 200 range queries
    t0 = time.perf_counter()
    bt = BPlusTree(order=32)
    keys = list(range(5000))
    rng.shuffle(keys)
    for k in keys:
        bt.put(k, k * 2)
    t1 = time.perf_counter()
    tot_hits = 0
    for q in range(200):
        lo = q * 20
        tot_hits += len(bt.range_query(lo, lo + 99))
    t2 = time.perf_counter()
    bt.verify_invariants()
    assert tot_hits == 200 * 100
    print(f"B+ TREE SELF-TEST PASS: fuzz=3000 steps (unique={len(ref)}), build_5k_ms={(t1-t0)*1000:.2f}, range_200x100_ms={(t2-t1)*1000:.2f}")


if __name__ == "__main__":
    self_test()
