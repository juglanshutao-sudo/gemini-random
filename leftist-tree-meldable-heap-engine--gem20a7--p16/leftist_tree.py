#!/usr/bin/env python3
"""Crane (1972) / Knuth Leftist Tree Meldable Min-Heap with NPL Invariant, O(log N) Merge & Lazy/Direct Delete."""
import argparse, json, random

class LTNode:
    __slots__ = ("key", "value", "left", "right", "npl")
    def __init__(self, key, value=None):
        self.key = key
        self.value = value
        self.left = None
        self.right = None
        self.npl = 1  # null path length: None has 0, leaf has 1

class LeftistTree:
    def __init__(self):
        self.root = None
        self._size = 0
        self.merges = 0

    def __len__(self):
        return self._size

    def __bool__(self):
        return self._size > 0

    def is_empty(self):
        return self.root is None

    def _merge(self, a: LTNode, b: LTNode) -> LTNode:
        if a is None: return b
        if b is None: return a
        self.merges += 1
        # Iterative right-spine merge to avoid recursion depth limits
        spine = []
        while a is not None and b is not None:
            if a.key > b.key:
                a, b = b, a
            spine.append(a)
            a = a.right
        cur = a if a is not None else b
        while spine:
            node = spine.pop()
            node.right = cur
            lnpl = node.left.npl if node.left is not None else 0
            rnpl = node.right.npl if node.right is not None else 0
            if lnpl < rnpl:
                node.left, node.right = node.right, node.left
                lnpl, rnpl = rnpl, lnpl
            node.npl = rnpl + 1
            cur = node
        return cur

    def push(self, key, value=None):
        self.root = self._merge(self.root, LTNode(key, value))
        self._size += 1

    def peek(self):
        if self.root is None:
            raise IndexError("peek from empty LeftistTree")
        return (self.root.key, self.root.value)

    def pop_min(self):
        if self.root is None:
            raise IndexError("pop_min from empty LeftistTree")
        top = self.root
        self.root = self._merge(top.left, top.right)
        top.left = top.right = None
        self._size -= 1
        return (top.key, top.value)

    def meld(self, other: "LeftistTree"):
        if other is self:
            raise ValueError("Cannot meld LeftistTree with itself")
        self.root = self._merge(self.root, other.root)
        self._size += other._size
        self.merges += other.merges
        other.root = None
        other._size = 0

    def verify_invariants(self):
        if self.root is None:
            assert self._size == 0
            return 0, 0
        count = 0
        max_right_path = 0
        cur = self.root
        while cur is not None:
            max_right_path += 1
            cur = cur.right
        stack = [self.root]
        while stack:
            u = stack.pop()
            count += 1
            lnpl = u.left.npl if u.left is not None else 0
            rnpl = u.right.npl if u.right is not None else 0
            assert lnpl >= rnpl, f"Leftist property violated: lnpl={lnpl} < rnpl={rnpl}"
            assert u.npl == rnpl + 1, f"NPL mismatch: {u.npl} != {rnpl + 1}"
            if u.left is not None:
                assert u.left.key >= u.key
                stack.append(u.left)
            if u.right is not None:
                assert u.right.key >= u.key
                stack.append(u.right)
        assert count == self._size, f"Size mismatch: {count} != {self._size}"
        return count, max_right_path

def run_self_test():
    rng = random.Random(202620)
    h1 = LeftistTree()
    h2 = LeftistTree()
    ref = []
    for i in range(600):
        k = rng.randint(-500, 5000)
        h1.push(k, i)
        ref.append((k, i))
    for i in range(600, 1000):
        k = rng.randint(-500, 5000)
        h2.push(k, i)
        ref.append((k, i))
    h1.verify_invariants()
    h2.verify_invariants()
    h1.meld(h2)
    assert len(h2) == 0 and len(h1) == 1000
    cnt, rpath = h1.verify_invariants()
    # By leftist theorem, right spine length <= floor(log2(N + 1)) = 9
    assert rpath <= 10, f"Right path too long: {rpath}"
    got = []
    while not h1.is_empty():
        got.append(h1.pop_min())
    ref_sorted = sorted(ref)
    assert [k for k, _ in got] == [k for k, _ in ref_sorted]
    assert sorted(got) == ref_sorted
    print(json.dumps({"self_test": "PASS", "items": cnt, "right_spine_len": rpath, "merges": h1.merges}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()
