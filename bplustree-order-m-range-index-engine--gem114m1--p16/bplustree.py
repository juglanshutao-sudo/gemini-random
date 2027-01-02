#!/usr/bin/env python3
"""
P16: Order-M B+ Tree with Linked-Leaf Range Index Engine
Batch: 20270102-gem-114m1 (gem114m1)
"""
import argparse
import bisect
import random
import sys
import time


class _Node:
    __slots__ = ("leaf", "keys", "vals", "children", "next")
    def __init__(self, leaf: bool):
        self.leaf = leaf
        self.keys = []
        self.vals = [] if leaf else None
        self.children = None if leaf else []
        self.next = None


class BPlusTree:
    """In-memory B+ Tree of configurable order M >= 3 (max M-1 keys per node)."""
    def __init__(self, order: int = 8):
        if order < 3:
            raise ValueError("B+ Tree order must be >= 3")
        self.order = order
        self.max_keys = order - 1
        self.min_keys = (order - 1) // 2
        self.root = _Node(leaf=True)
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
            return leaf.vals[idx]
        return default

    def insert(self, key, val):
        res = self._insert_rec(self.root, key, val)
        if res is not None:
            sep_key, right = res
            new_root = _Node(leaf=False)
            new_root.keys = [sep_key]
            new_root.children = [self.root, right]
            self.root = new_root

    def _insert_rec(self, node: _Node, key, val):
        if node.leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.vals[idx] = val
                return None
            node.keys.insert(idx, key)
            node.vals.insert(idx, val)
            self._size += 1
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                right = _Node(leaf=True)
                right.keys = node.keys[mid:]
                right.vals = node.vals[mid:]
                right.next = node.next
                node.keys = node.keys[:mid]
                node.vals = node.vals[:mid]
                node.next = right
                return right.keys[0], right
            return None
        idx = bisect.bisect_right(node.keys, key)
        res = self._insert_rec(node.children[idx], key, val)
        if res is not None:
            sep_key, right = res
            node.keys.insert(idx, sep_key)
            node.children.insert(idx + 1, right)
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                up_key = node.keys[mid]
                sib = _Node(leaf=False)
                sib.keys = node.keys[mid + 1:]
                sib.children = node.children[mid + 1:]
                node.keys = node.keys[:mid]
                node.children = node.children[:mid + 1]
                return up_key, sib
        return None

    def delete(self, key) -> bool:
        deleted = self._delete_rec(self.root, key)
        if deleted and not self.root.leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]
        return deleted

    def _delete_rec(self, node: _Node, key) -> bool:
        if node.leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.keys.pop(idx)
                node.vals.pop(idx)
                self._size -= 1
                return True
            return False
        idx = bisect.bisect_right(node.keys, key)
        child = node.children[idx]
        if not self._delete_rec(child, key):
            return False
        if len(child.keys) < self.min_keys:
            self._rebalance(node, idx)
        return True

    def _rebalance(self, parent: _Node, idx: int):
        child = parent.children[idx]
        # Borrow from left sibling
        if idx > 0 and len(parent.children[idx - 1].keys) > self.min_keys:
            left = parent.children[idx - 1]
            if child.leaf:
                child.keys.insert(0, left.keys.pop())
                child.vals.insert(0, left.vals.pop())
                parent.keys[idx - 1] = child.keys[0]
            else:
                child.keys.insert(0, parent.keys[idx - 1])
                parent.keys[idx - 1] = left.keys.pop()
                child.children.insert(0, left.children.pop())
            return
        # Borrow from right sibling
        if idx + 1 < len(parent.children) and len(parent.children[idx + 1].keys) > self.min_keys:
            right = parent.children[idx + 1]
            if child.leaf:
                child.keys.append(right.keys.pop(0))
                child.vals.append(right.vals.pop(0))
                parent.keys[idx] = right.keys[0]
            else:
                child.keys.append(parent.keys[idx])
                parent.keys[idx] = right.keys.pop(0)
                child.children.append(right.children.pop(0))
            return
        # Merge with left or right sibling
        if idx > 0:
            left = parent.children[idx - 1]
            sep = parent.keys.pop(idx - 1)
            parent.children.pop(idx)
            if child.leaf:
                left.keys.extend(child.keys)
                left.vals.extend(child.vals)
                left.next = child.next
            else:
                left.keys.append(sep)
                left.keys.extend(child.keys)
                left.children.extend(child.children)
        else:
            right = parent.children[idx + 1]
            sep = parent.keys.pop(idx)
            parent.children.pop(idx + 1)
            if child.leaf:
                child.keys.extend(right.keys)
                child.vals.extend(right.vals)
                child.next = right.next
            else:
                child.keys.append(sep)
                child.keys.extend(right.keys)
                child.children.extend(right.children)

    def range_query(self, lo, hi) -> list:
        if lo > hi:
            return []
        leaf = self._find_leaf(lo)
        out = []
        while leaf is not None:
            idx = bisect.bisect_left(leaf.keys, lo)
            for i in range(idx, len(leaf.keys)):
                k = leaf.keys[i]
                if k > hi:
                    return out
                out.append((k, leaf.vals[i]))
            leaf = leaf.next
        return out

    def verify_invariants(self):
        depths = set()
        leaf_keys = []
        def dfs(n: _Node, depth: int, is_root: bool):
            assert len(n.keys) <= self.max_keys, "max_keys violated"
            if not is_root:
                assert len(n.keys) >= self.min_keys, "min_keys violated"
            assert all(n.keys[i] < n.keys[i + 1] for i in range(len(n.keys) - 1)), "keys not strictly sorted"
            if n.leaf:
                depths.add(depth)
                assert len(n.keys) == len(n.vals)
                leaf_keys.extend(n.keys)
            else:
                assert len(n.children) == len(n.keys) + 1
                for ch in n.children:
                    dfs(ch, depth + 1, False)
        dfs(self.root, 0, True)
        assert len(depths) == 1, f"unbalanced leaf depths: {depths}"
        assert len(leaf_keys) == self._size
        assert all(leaf_keys[i] < leaf_keys[i + 1] for i in range(len(leaf_keys) - 1))
        # Verify linked leaf chain matches DFS leaf order
        cur = self.root
        while not cur.leaf:
            cur = cur.children[0]
        chain = []
        while cur is not None:
            chain.extend(cur.keys)
            cur = cur.next
        assert chain == leaf_keys, "leaf linked-list mismatch"


def self_test() -> int:
    rng = random.Random(114016)
    for order in (4, 7):
        bt = BPlusTree(order=order)
        ref = {}
        for step in range(3000):
            op = rng.random()
            k = rng.randrange(0, 600)
            if op < 0.50:
                v = step
                bt.insert(k, v)
                ref[k] = v
            elif op < 0.78:
                assert bt.delete(k) == (k in ref)
                ref.pop(k, None)
            elif op < 0.90:
                assert bt.get(k) == ref.get(k)
            else:
                lo = rng.randrange(0, 600)
                hi = lo + rng.randrange(0, 80)
                expected = sorted((rk, rv) for rk, rv in ref.items() if lo <= rk <= hi)
                assert bt.range_query(lo, hi) == expected
            if step % 250 == 0:
                bt.verify_invariants()
        bt.verify_invariants()
        assert len(bt) == len(ref)

    # Micro-benchmark: 5,000 inserts + 500 range scans
    bt2 = BPlusTree(order=16)
    t0 = time.perf_counter()
    for i in range(5000):
        bt2.insert((i * 7919) % 5000, i)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    tot_hits = 0
    for q in range(500):
        lo = (q * 10) % 4800
        tot_hits += len(bt2.range_query(lo, lo + 50))
    t_rng = (time.perf_counter() - t1) * 1000.0
    bt2.verify_invariants()
    print(f"BPLUSTREE SELF-TEST PASS: fuzz=2x3000 steps (orders 4,7), ins_5000_ms={t_ins:.2f}, range_500_ms={t_rng:.2f}, hits={tot_hits}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Order-M B+ Tree Range Index Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test())
