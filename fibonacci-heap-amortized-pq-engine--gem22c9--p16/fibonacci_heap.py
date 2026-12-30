#!/usr/bin/env python3
# Pure-Python Fibonacci Heap with O(1) amortized insert/meld/decrease_key and cascading cut.
import argparse
import math
import random
from typing import Any, Optional

class FibNode:
    __slots__ = ("key", "val", "degree", "mark", "parent", "child", "left", "right")
    def __init__(self, key: Any, val: Any = None):
        self.key = key
        self.val = val
        self.degree = 0
        self.mark = False
        self.parent: Optional["FibNode"] = None
        self.child: Optional["FibNode"] = None
        self.left: "FibNode" = self
        self.right: "FibNode" = self

class FibonacciHeap:
    def __init__(self):
        self.min_node: Optional[FibNode] = None
        self.n: int = 0

    def __len__(self) -> int:
        return self.n

    def _add_to_root(self, node: FibNode):
        node.parent = None
        if self.min_node is None:
            node.left = node.right = node
            self.min_node = node
        else:
            node.left = self.min_node
            node.right = self.min_node.right
            self.min_node.right.left = node
            self.min_node.right = node
            if node.key < self.min_node.key:
                self.min_node = node

    def _remove_from_list(self, node: FibNode):
        node.left.right = node.right
        node.right.left = node.left

    def insert(self, key: Any, val: Any = None) -> FibNode:
        node = FibNode(key, val)
        self._add_to_root(node)
        self.n += 1
        return node

    def peek_min(self) -> Optional[FibNode]:
        return self.min_node

    def meld(self, other: "FibonacciHeap"):
        if other is self or other.min_node is None:
            return
        if self.min_node is None:
            self.min_node = other.min_node
            self.n = other.n
        else:
            a_right = self.min_node.right
            b_left = other.min_node.left
            self.min_node.right = other.min_node
            other.min_node.left = self.min_node
            a_right.left = b_left
            b_left.right = a_right
            if other.min_node.key < self.min_node.key:
                self.min_node = other.min_node
            self.n += other.n
        other.min_node = None
        other.n = 0

    def _link(self, y: FibNode, x: FibNode):
        self._remove_from_list(y)
        y.parent = x
        if x.child is None:
            x.child = y
            y.left = y.right = y
        else:
            y.left = x.child
            y.right = x.child.right
            x.child.right.left = y
            x.child.right = y
        x.degree += 1
        y.mark = False

    def _iter_list(self, start: Optional[FibNode]):
        if start is None:
            return []
        res = []
        cur = start
        while True:
            res.append(cur)
            cur = cur.right
            if cur is start:
                break
        return res

    def _consolidate(self):
        max_deg = int(math.log2(max(self.n, 1)) * 2.5) + 4
        A: list[Optional[FibNode]] = [None] * max_deg
        for w in self._iter_list(self.min_node):
            x = w
            d = x.degree
            while d >= len(A):
                A.extend([None] * len(A))
            while A[d] is not None:
                y = A[d]
                assert y is not None
                if x.key > y.key:
                    x, y = y, x
                self._link(y, x)
                A[d] = None
                d += 1
                if d >= len(A):
                    A.extend([None] * len(A))
            A[d] = x
        self.min_node = None
        for node in A:
            if node is not None:
                node.left = node.right = node
                node.parent = None
                self._add_to_root(node)

    def extract_min(self) -> Optional[FibNode]:
        z = self.min_node
        if z is None:
            return None
        for child in self._iter_list(z.child):
            child.parent = None
            child.mark = False
            self._add_to_root(child)
        z.child = None
        if z.right is z:
            self.min_node = None
        else:
            self._remove_from_list(z)
            self.min_node = z.right
            self._consolidate()
        self.n -= 1
        return z

    def _cut(self, x: FibNode, y: FibNode):
        if x.right is x:
            y.child = None
        else:
            self._remove_from_list(x)
            if y.child is x:
                y.child = x.right
        y.degree -= 1
        x.parent = None
        x.mark = False
        self._add_to_root(x)

    def _cascading_cut(self, y: FibNode):
        z = y.parent
        if z is not None:
            if not y.mark:
                y.mark = True
            else:
                self._cut(y, z)
                self._cascading_cut(z)

    def decrease_key(self, x: FibNode, new_key: Any):
        if new_key > x.key:
            raise ValueError("new_key must be <= current key")
        x.key = new_key
        y = x.parent
        if y is not None and x.key < y.key:
            self._cut(x, y)
            self._cascading_cut(y)
        if self.min_node is None or x.key < self.min_node.key:
            self.min_node = x

    def delete(self, x: FibNode):
        # Generic key-type-safe deletion: promote x to root list, set min_node = x, then extract_min
        y = x.parent
        if y is not None:
            self._cut(x, y)
            self._cascading_cut(y)
        self.min_node = x
        self.extract_min()

    def verify_invariants(self) -> int:
        if self.min_node is None:
            assert self.n == 0
            return 0
        count = 0
        def check_tree(node: FibNode, parent: Optional[FibNode]):
            nonlocal count
            count += 1
            assert node.parent is parent
            if parent is not None:
                assert parent.key <= node.key
            children = self._iter_list(node.child)
            assert len(children) == node.degree
            for ch in children:
                check_tree(ch, node)
        roots = self._iter_list(self.min_node)
        for r in roots:
            assert r.key >= self.min_node.key
            check_tree(r, None)
        assert count == self.n, f"Node count mismatch: {count} != {self.n}"
        return count

def self_test():
    # 1. Edge cases: meld(self), non-numeric tuple keys, duplicate -inf delete
    h_edge = FibonacciHeap()
    n1 = h_edge.insert((1, "a"), "p1")
    n2 = h_edge.insert((2, "b"), "p2")
    h_edge.meld(h_edge)
    assert len(h_edge) == 2
    h_edge.delete(n2)
    assert len(h_edge) == 1 and h_edge.extract_min().val == "p1"

    h_inf = FibonacciHeap()
    ni1 = h_inf.insert(float("-inf"), "keep_inf")
    ni2 = h_inf.insert(5.0, "del_me")
    h_inf.delete(ni2)
    assert len(h_inf) == 1 and h_inf.extract_min().val == "keep_inf"

    # 2. 1500-op randomized stress test
    rng = random.Random(202622)
    fh = FibonacciHeap()
    ref = {}
    nodes = {}
    uid = 0
    for step in range(1500):
        op = rng.random()
        if op < 0.45 or len(nodes) == 0:
            k = rng.randint(1, 5000)
            nd = fh.insert(k, {"id": uid})
            nodes[uid] = nd
            ref[uid] = k
            uid += 1
        elif op < 0.65:
            pick = rng.choice(list(nodes.keys()))
            new_k = ref[pick] - rng.randint(0, 200)
            fh.decrease_key(nodes[pick], new_k)
            ref[pick] = new_k
        elif op < 0.75:
            h2 = FibonacciHeap()
            for _ in range(3):
                k = rng.randint(1, 5000)
                nd = h2.insert(k, {"id": uid})
                nodes[uid] = nd
                ref[uid] = k
                uid += 1
            fh.meld(h2)
        elif op < 0.85:
            pick = rng.choice(list(nodes.keys()))
            fh.delete(nodes.pop(pick))
            ref.pop(pick)
        else:
            m = fh.extract_min()
            assert m is not None
            exp_min = min(ref.values())
            assert m.key == exp_min
            rid = m.val["id"]
            nodes.pop(rid)
            ref.pop(rid)
        if step % 200 == 0:
            fh.verify_invariants()
    while len(fh) > 0:
        m = fh.extract_min()
        assert m is not None
        assert m.key == min(ref.values())
        rid = m.val["id"]
        nodes.pop(rid)
        ref.pop(rid)
    assert len(ref) == 0
    fh.verify_invariants()
    print("FibonacciHeap self-test PASS: ops=1500, meld_self & tuple/-inf delete verified=true")

def main():
    ap = argparse.ArgumentParser(description="Fibonacci Heap amortized O(1) decrease-key PQ engine")
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    self_test()

if __name__ == "__main__":
    main()
