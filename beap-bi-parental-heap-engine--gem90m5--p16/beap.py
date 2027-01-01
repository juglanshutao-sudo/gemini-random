#!/usr/bin/env python3
"""
P16: Beap (Bi-Parental Heap, Munro & Suwanda 1980) Implicit Data Structure Engine
Batch: 20270101-gem-90m5 (gem90m5)

Implicit array layout with triangular blocks:
  Block h (1-indexed) starts at index s(h) = h*(h-1)//2 and has h elements (positions j in 0..h-1).
  Each element at (h, j) has up to two parents: (h-1, j-1) if j>0 and (h-1, j) if j<h-1,
  and up to two children: (h+1, j) and (h+1, j+1).
Supports O(sqrt(n)) push, pop_min, and contains search with zero pointer overhead.
"""
import math
import random
import time


def _idx(h: int, j: int) -> int:
    return h * (h - 1) // 2 + j


def _coords(idx: int) -> tuple:
    h = int((math.isqrt(8 * idx + 1) + 1) // 2)
    j = idx - h * (h - 1) // 2
    return h, j


class Beap:
    def __init__(self):
        self._a = []

    def __len__(self) -> int:
        return len(self._a)

    def peek(self):
        if not self._a:
            raise IndexError("peek from empty Beap")
        return self._a[0]

    def push(self, val):
        self._a.append(val)
        self._sift_up(len(self._a) - 1)

    def _sift_up(self, idx: int):
        a = self._a
        while idx > 0:
            h, j = _coords(idx)
            best_p = -1
            if j > 0:
                p1 = _idx(h - 1, j - 1)
                best_p = p1
            if j < h - 1:
                p2 = _idx(h - 1, j)
                if best_p == -1 or a[p2] > a[best_p]:
                    best_p = p2
            if a[idx] < a[best_p]:
                a[idx], a[best_p] = a[best_p], a[idx]
                idx = best_p
            else:
                break

    def _sift_down(self, idx: int):
        a = self._a
        n = len(a)
        while True:
            h, j = _coords(idx)
            c1 = _idx(h + 1, j)
            if c1 >= n:
                break
            c2 = c1 + 1
            sm = c2 if (c2 < n and a[c2] < a[c1]) else c1
            if a[sm] < a[idx]:
                a[idx], a[sm] = a[sm], a[idx]
                idx = sm
            else:
                break

    def pop_min(self):
        if not self._a:
            raise IndexError("pop_min from empty Beap")
        mn = self._a[0]
        last = self._a.pop()
        if self._a:
            self._a[0] = last
            self._sift_down(0)
        return mn

    def contains(self, target) -> bool:
        """O(sqrt(n)) staircase search starting from bottom-left corner of the triangular lattice."""
        n = len(self._a)
        if n == 0:
            return False
        a = self._a
        h, _ = _coords(n - 1)
        j = 0
        # Start at bottom-most valid row in column 0
        while h >= 1 and _idx(h, j) >= n:
            h -= 1
        while h >= 1 and j < h:
            idx = _idx(h, j)
            if idx >= n:
                h -= 1
                continue
            v = a[idx]
            if v == target:
                return True
            if target > v:
                # Eliminate column j; advance to largest valid row in column j+1 (Young tableau saddleback)
                if _idx(h + 1, j + 1) < n:
                    h += 1; j += 1
                elif j + 1 < h and _idx(h, j + 1) < n:
                    j += 1
                elif j + 1 < h - 1 and _idx(h - 1, j + 1) < n:
                    h -= 1; j += 1
                else:
                    return False
            else:
                # Target < v: move up to right-parent (h-1, j); if j == h-1, no right-parent exists
                if j < h - 1:
                    h -= 1
                else:
                    return False
        return False

    def verify_invariant(self):
        n = len(self._a)
        for i in range(1, n):
            h, j = _coords(i)
            if j > 0:
                assert self._a[_idx(h - 1, j - 1)] <= self._a[i]
            if j < h - 1:
                assert self._a[_idx(h - 1, j)] <= self._a[i]


def self_test():
    rng = random.Random(20270101)
    b = Beap()
    ref = []
    for step in range(3000):
        op = rng.random()
        if op < 0.55 or not ref:
            val = rng.randint(-500, 500)
            b.push(val)
            ref.append(val)
            ref.sort()
        elif op < 0.80:
            got = b.pop_min()
            exp = ref.pop(0)
            assert got == exp, f"step {step}: {got} != {exp}"
        else:
            q = ref[rng.randrange(len(ref))] if rng.random() < 0.6 else rng.randint(-600, 600)
            assert b.contains(q) == (q in ref), f"contains mismatch for {q}"
        if step % 200 == 0:
            b.verify_invariant()
    b.verify_invariant()
    while ref:
        assert b.pop_min() == ref.pop(0)

    # Benchmark 2,000 items
    t0 = time.perf_counter()
    b2 = Beap()
    data = [rng.randint(0, 100000) for _ in range(2000)]
    for x in data:
        b2.push(x)
    t_build = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    out = [b2.pop_min() for _ in range(2000)]
    t_drain = (time.perf_counter() - t1) * 1000
    assert out == sorted(data)
    print(f"BEAP SELF-TEST PASS: fuzz=3000 steps, build_2000_ms={t_build:.2f}, drain_2000_ms={t_drain:.2f}")


if __name__ == "__main__":
    self_test()
