#!/usr/bin/env python3
"""
P16: Skew Heap Self-Adjusting Meldable Priority Queue Engine
Sleator & Tarjan (1986), SIAM Journal on Computing 15(1):52-69.
Batch: 20261231-gem-55a7 (gem55a7)
"""
import heapq
import random
import time


class SkewNode:
    __slots__ = ("key", "val", "left", "right")

    def __init__(self, key, val=None):
        self.key = key
        self.val = val
        self.left = None
        self.right = None


def merge_skew(a: SkewNode | None, b: SkewNode | None) -> SkewNode | None:
    """Iterative top-down skew heap merge (avoids recursion limit on skewed chains)."""
    if a is None:
        return b
    if b is None:
        return a
    # Collect spine nodes to swap children unconditionally on the way up
    spine = []
    while a is not None and b is not None:
        if a.key <= b.key:
            spine.append(a)
            a = a.right
        else:
            spine.append(b)
            b = b.right
    cur = a if a is not None else b
    for node in reversed(spine):
        node.right = node.left
        node.left = cur
        cur = node
    return cur


class SkewHeap:
    def __init__(self):
        self.root: SkewNode | None = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def peek(self):
        if self.root is None:
            raise IndexError("peek from empty SkewHeap")
        return self.root.key, self.root.val

    def push(self, key, val=None) -> None:
        self.root = merge_skew(self.root, SkewNode(key, val))
        self._size += 1

    def pop_min(self):
        if self.root is None:
            raise IndexError("pop_min from empty SkewHeap")
        top = self.root
        self.root = merge_skew(top.left, top.right)
        self._size -= 1
        return top.key, top.val

    def meld(self, other: "SkewHeap") -> None:
        if other is self:
            raise ValueError("Cannot meld a SkewHeap with itself")
        self.root = merge_skew(self.root, other.root)
        self._size += other._size
        other.root = None
        other._size = 0

    def assert_invariants(self) -> int:
        """Iterative verification of min-heap order and exact node count."""
        if self.root is None:
            assert self._size == 0
            return 0
        stack = [self.root]
        cnt = 0
        while stack:
            node = stack.pop()
            cnt += 1
            if node.left is not None:
                assert node.key <= node.left.key, f"Heap violation: {node.key} > {node.left.key}"
                stack.append(node.left)
            if node.right is not None:
                assert node.key <= node.right.key, f"Heap violation: {node.key} > {node.right.key}"
                stack.append(node.right)
        assert cnt == self._size, f"Size mismatch: {cnt} != {self._size}"
        return cnt


def run_tests():
    rng = random.Random(5516)
    heaps = [SkewHeap() for _ in range(4)]
    refs = [[] for _ in range(4)]

    # 3,000-step differential fuzzing against heapq including multi-heap meld
    for step in range(3000):
        op = rng.random()
        idx = rng.randrange(4)
        if op < 0.55:
            k = rng.randint(-5000, 5000)
            heaps[idx].push(k, step)
            heapq.heappush(refs[idx], k)
        elif op < 0.85:
            if refs[idx]:
                got_k, _ = heaps[idx].pop_min()
                exp_k = heapq.heappop(refs[idx])
                assert got_k == exp_k, f"Step {step}: {got_k} != {exp_k}"
        else:
            j = (idx + rng.randint(1, 3)) % 4
            heaps[idx].meld(heaps[j])
            refs[idx].extend(refs[j])
            heapq.heapify(refs[idx])
            refs[j].clear()
        if step % 300 == 0:
            for h in heaps:
                h.assert_invariants()

    # Drain all remaining and verify
    for h, ref in zip(heaps, refs):
        h.assert_invariants()
        while ref:
            assert h.pop_min()[0] == heapq.heappop(ref)
        assert len(h) == 0

    # Self-meld guard test
    h0 = SkewHeap()
    h0.push(1)
    try:
        h0.meld(h0)
        raise AssertionError("Self-meld should raise ValueError")
    except ValueError:
        pass

    # Benchmark 2000-element build+meld + drain
    t0 = time.perf_counter()
    ha, hb = SkewHeap(), SkewHeap()
    for i in range(1000):
        ha.push(rng.random(), i)
        hb.push(rng.random(), i + 1000)
    ha.meld(hb)
    t1 = time.perf_counter()
    prev = -1.0
    while len(ha):
        k, _ = ha.pop_min()
        assert k >= prev
        prev = k
    t2 = time.perf_counter()
    print(f"SKEW-HEAP PASS: fuzz=3000 steps, build_meld_2000_ms={(t1-t0)*1000:.2f}, drain_2000_ms={(t2-t1)*1000:.2f}")


if __name__ == "__main__":
    run_tests()
