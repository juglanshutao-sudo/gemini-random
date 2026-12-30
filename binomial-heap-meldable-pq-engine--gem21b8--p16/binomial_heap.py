#!/usr/bin/env python3
"""Binomial Heap O(log n) Worst-Case Meldable Priority Queue Engine (Batch 21 P16)."""
import argparse
import heapq
import json
import random


class BinomialNode:
    __slots__ = ("key", "val", "degree", "parent", "child", "sibling")

    def __init__(self, key, val=None):
        self.key = key
        self.val = val
        self.degree = 0
        self.parent = None
        self.child = None
        self.sibling = None


def _link_trees(y: BinomialNode, z: BinomialNode):
    """Make y a child of z (assumes z.key <= y.key and y.degree == z.degree)."""
    y.parent = z
    y.sibling = z.child
    z.child = y
    z.degree += 1


def _merge_root_lists(h1: BinomialNode, h2: BinomialNode):
    """Merge two root lists sorted by non-decreasing degree."""
    if not h1:
        return h2
    if not h2:
        return h1
    if h1.degree <= h2.degree:
        head = h1
        h1 = h1.sibling
    else:
        head = h2
        h2 = h2.sibling
    tail = head
    while h1 and h2:
        if h1.degree <= h2.degree:
            tail.sibling = h1
            h1 = h1.sibling
        else:
            tail.sibling = h2
            h2 = h2.sibling
        tail = tail.sibling
    tail.sibling = h1 if h1 else h2
    return head


def _union_roots(h1: BinomialNode, h2: BinomialNode):
    head = _merge_root_lists(h1, h2)
    if not head:
        return None
    prev = None
    curr = head
    nxt = curr.sibling
    while nxt:
        if curr.degree != nxt.degree or (nxt.sibling is not None and nxt.sibling.degree == curr.degree):
            prev = curr
            curr = nxt
        elif curr.key <= nxt.key:
            curr.sibling = nxt.sibling
            _link_trees(nxt, curr)
        else:
            if prev is None:
                head = nxt
            else:
                prev.sibling = nxt
            _link_trees(curr, nxt)
            curr = nxt
        nxt = curr.sibling
    return head


class BinomialHeap:
    def __init__(self):
        self.head = None
        self._size = 0

    def __len__(self):
        return self._size

    def is_empty(self):
        return self._size == 0

    def push(self, key, val=None):
        node = BinomialNode(key, val)
        self.head = _union_roots(self.head, node)
        self._size += 1
        return node

    def peek(self):
        if not self.head:
            raise IndexError("peek from empty BinomialHeap")
        best = self.head
        curr = self.head.sibling
        while curr:
            if curr.key < best.key:
                best = curr
            curr = curr.sibling
        return best.key, best.val

    def pop_min(self):
        if not self.head:
            raise IndexError("pop_min from empty BinomialHeap")
        prev_best = None
        best = self.head
        prev = self.head
        curr = self.head.sibling
        while curr:
            if curr.key < best.key:
                best = curr
                prev_best = prev
            prev = curr
            curr = curr.sibling

        if prev_best is None:
            self.head = best.sibling
        else:
            prev_best.sibling = best.sibling

        # Reverse best's child list to form valid ascending-degree root list
        rev = None
        ch = best.child
        while ch:
            nxt = ch.sibling
            ch.parent = None
            ch.sibling = rev
            rev = ch
            ch = nxt

        self.head = _union_roots(self.head, rev)
        self._size -= 1
        return best.key, best.val

    def meld(self, other: "BinomialHeap"):
        if self is other:
            raise ValueError("Cannot meld a BinomialHeap with itself")
        self.head = _union_roots(self.head, other.head)
        self._size += other._size
        other.head = None
        other._size = 0

    def verify_invariants(self):
        """Verify strictly increasing root degrees, binomial tree sizes 2^k, and min-heap property."""
        total = 0
        prev_deg = -1
        curr = self.head
        while curr:
            assert curr.parent is None
            assert curr.degree > prev_deg, f"Duplicate/unsorted root degree {curr.degree} <= {prev_deg}"
            prev_deg = curr.degree
            total += self._check_tree(curr)
            curr = curr.sibling
        assert total == self._size, f"Size mismatch: counted {total} vs {self._size}"
        return True

    def _check_tree(self, node: BinomialNode) -> int:
        cnt = 1
        expected_deg = node.degree - 1
        ch = node.child
        while ch:
            assert ch.parent is node
            assert ch.key >= node.key, f"Heap violation: child {ch.key} < parent {node.key}"
            assert ch.degree == expected_deg, f"Binomial degree violation: {ch.degree} != {expected_deg}"
            cnt += self._check_tree(ch)
            expected_deg -= 1
            ch = ch.sibling
        assert expected_deg == -1
        assert cnt == (1 << node.degree), f"Tree size {cnt} != 2^{node.degree}"
        return cnt


def self_test():
    rng = random.Random(2116)
    heaps = [BinomialHeap() for _ in range(4)]
    refs = [[] for _ in range(4)]
    for step in range(1200):
        idx = rng.randrange(4)
        op = rng.random()
        if op < 0.55:
            k = rng.randint(-500, 500)
            heaps[idx].push(k, object())
            heapq.heappush(refs[idx], k)
        elif op < 0.85:
            if refs[idx]:
                pk, _ = heaps[idx].peek()
                assert pk == refs[idx][0]
                k, _ = heaps[idx].pop_min()
                rk = heapq.heappop(refs[idx])
                assert k == rk
        else:
            j = rng.randrange(4)
            if j != idx:
                heaps[idx].meld(heaps[j])
                refs[idx].extend(refs[j])
                heapq.heapify(refs[idx])
                refs[j].clear()
        if step % 100 == 0:
            for h in heaps:
                h.verify_invariants()
    for h, r in zip(heaps, refs):
        h.verify_invariants()
        while r:
            assert h.pop_min()[0] == heapq.heappop(r)
        assert h.is_empty()
    print(json.dumps({"self_test": "PASS", "ops": 1200, "invariants_verified": True}))


def main():
    ap = argparse.ArgumentParser(description="Binomial Heap O(log n) meldable priority queue")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()


if __name__ == "__main__":
    main()
