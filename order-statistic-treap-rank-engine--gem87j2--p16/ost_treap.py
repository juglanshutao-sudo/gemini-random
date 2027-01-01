#!/usr/bin/env python3
"""
P16: Randomized Order-Statistic Treap (Rank / Select / Range-Count Engine)
Batch: 20270101-gem-87j2 (gem87j2)
"""
import bisect
import random
import time


class Node:
    __slots__ = ("key", "prio", "left", "right", "size")

    def __init__(self, key: int, prio: int):
        self.key = key
        self.prio = prio
        self.left = None
        self.right = None
        self.size = 1


def _sz(n) -> int:
    return n.size if n is not None else 0


def _pull(n):
    if n is not None:
        n.size = 1 + _sz(n.left) + _sz(n.right)


def _split(root, key: int):
    """Split treap into (< key) and (>= key)."""
    if root is None:
        return None, None
    if root.key < key:
        rl, rr = _split(root.right, key)
        root.right = rl
        _pull(root)
        return root, rr
    else:
        ll, lr = _split(root.left, key)
        root.left = lr
        _pull(root)
        return ll, root


def _merge(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a.prio > b.prio:
        a.right = _merge(a.right, b)
        _pull(a)
        return a
    else:
        b.left = _merge(a, b.left)
        _pull(b)
        return b


class OrderStatisticTreap:
    def __init__(self, seed: int = 87):
        self.root = None
        self._rng = random.Random(seed)

    def __len__(self) -> int:
        return _sz(self.root)

    def insert(self, key: int):
        a, b = _split(self.root, key)
        node = Node(key, self._rng.getrandbits(60))
        self.root = _merge(_merge(a, node), b)

    def delete(self, key: int) -> bool:
        a, b = _split(self.root, key)
        mid, c = _split(b, key + 1)
        if mid is None:
            self.root = _merge(a, c)
            return False
        # Delete one occurrence of key
        mid = _merge(mid.left, mid.right)
        self.root = _merge(_merge(a, mid), c)
        return True

    def kth(self, k: int) -> int:
        if k < 0 or k >= len(self):
            raise IndexError(f"k={k} out of bounds for size {len(self)}")
        cur = self.root
        while cur is not None:
            lsz = _sz(cur.left)
            if k == lsz:
                return cur.key
            elif k < lsz:
                cur = cur.left
            else:
                k -= lsz + 1
                cur = cur.right
        raise RuntimeError("Unreachable")

    def rank(self, key: int) -> int:
        """Count elements strictly less than key."""
        cur = self.root
        ans = 0
        while cur is not None:
            if key <= cur.key:
                cur = cur.left
            else:
                ans += _sz(cur.left) + 1
                cur = cur.right
        return ans

    def range_count(self, lo: int, hi: int) -> int:
        """Count elements in [lo, hi]."""
        if hi < lo:
            return 0
        return self.rank(hi + 1) - self.rank(lo)


def self_test():
    rng = random.Random(20270101)
    tr = OrderStatisticTreap(seed=42)
    ref = []
    for _ in range(5000):
        op = rng.random()
        if op < 0.45 or not ref:
            x = rng.randint(-500, 500)
            tr.insert(x)
            bisect.insort(ref, x)
        elif op < 0.70:
            x = rng.choice(ref) if rng.random() < 0.7 else rng.randint(-500, 500)
            got = tr.delete(x)
            idx = bisect.bisect_left(ref, x)
            exp = idx < len(ref) and ref[idx] == x
            if exp:
                ref.pop(idx)
            assert got == exp
        elif op < 0.85:
            k = rng.randrange(len(ref))
            assert tr.kth(k) == ref[k]
        else:
            lo = rng.randint(-520, 520)
            hi = lo + rng.randint(0, 200)
            exp_rc = bisect.bisect_right(ref, hi) - bisect.bisect_left(ref, lo)
            assert tr.range_count(lo, hi) == exp_rc
        assert len(tr) == len(ref)

    t0 = time.perf_counter()
    tr2 = OrderStatisticTreap(seed=99)
    for i in range(4000):
        tr2.insert(rng.randint(0, 100000))
    for i in range(1000):
        tr2.kth(i * 3)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"OST-TREAP SELF-TEST PASS: fuzz=5000 steps, final_len={len(tr)}, bench_4k_ins_1k_kth_ms={dt_ms:.2f}")


if __name__ == "__main__":
    self_test()
