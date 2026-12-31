#!/usr/bin/env python3
"""
P16: Atkinson et al. (1986) Min-Max Heap Double-Ended Priority Queue Engine
Batch: 20261231-gem-65m8 (gem65m8)
Supports O(1) peek_min/peek_max and O(log n) push/pop_min/pop_max.
"""
import random
import time


class MinMaxHeap:
    def __init__(self, items=None):
        self._a = []
        if items:
            for x in items:
                self.push(x)

    def __len__(self):
        return len(self._a)

    @staticmethod
    def _is_min_level(i: int) -> bool:
        return ((i + 1).bit_length() - 1) % 2 == 0

    def peek_min(self):
        if not self._a:
            raise IndexError("empty heap")
        return self._a[0]

    def peek_max(self):
        n = len(self._a)
        if n == 0:
            raise IndexError("empty heap")
        if n == 1:
            return self._a[0]
        if n == 2:
            return self._a[1]
        return self._a[1] if self._a[1] >= self._a[2] else self._a[2]

    def push(self, val):
        a = self._a
        a.append(val)
        self._bubble_up(len(a) - 1)

    def _bubble_up(self, i: int):
        if i == 0:
            return
        a = self._a
        p = (i - 1) // 2
        if self._is_min_level(i):
            if a[i] > a[p]:
                a[i], a[p] = a[p], a[i]
                self._bubble_up_max(p)
            else:
                self._bubble_up_min(i)
        else:
            if a[i] < a[p]:
                a[i], a[p] = a[p], a[i]
                self._bubble_up_min(p)
            else:
                self._bubble_up_max(i)

    def _bubble_up_min(self, i: int):
        a = self._a
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if a[i] < a[gp]:
                a[i], a[gp] = a[gp], a[i]
                i = gp
            else:
                break

    def _bubble_up_max(self, i: int):
        a = self._a
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if a[i] > a[gp]:
                a[i], a[gp] = a[gp], a[i]
                i = gp
            else:
                break

    def pop_min(self):
        a = self._a
        if not a:
            raise IndexError("empty heap")
        res = a[0]
        last = a.pop()
        if a:
            a[0] = last
            self._trickle_down_min(0)
        return res

    def pop_max(self):
        a = self._a
        n = len(a)
        if n == 0:
            raise IndexError("empty heap")
        if n == 1:
            return a.pop()
        if n == 2:
            return a.pop()
        idx = 1 if a[1] >= a[2] else 2
        res = a[idx]
        last = a.pop()
        if idx < len(a):
            a[idx] = last
            self._trickle_down_max(idx)
        return res

    def _children_and_grandchildren(self, i: int):
        n = len(self._a)
        res = []
        c1, c2 = 2 * i + 1, 2 * i + 2
        if c1 < n:
            res.append((c1, False))
            for g in (2 * c1 + 1, 2 * c1 + 2):
                if g < n:
                    res.append((g, True))
        if c2 < n:
            res.append((c2, False))
            for g in (2 * c2 + 1, 2 * c2 + 2):
                if g < n:
                    res.append((g, True))
        return res

    def _trickle_down_min(self, i: int):
        a = self._a
        while True:
            cand = self._children_and_grandchildren(i)
            if not cand:
                break
            m_idx, is_gc = min(cand, key=lambda t: a[t[0]])
            if a[m_idx] >= a[i]:
                break
            a[i], a[m_idx] = a[m_idx], a[i]
            if is_gc:
                p = (m_idx - 1) // 2
                if a[m_idx] > a[p]:
                    a[m_idx], a[p] = a[p], a[m_idx]
                i = m_idx
            else:
                break

    def _trickle_down_max(self, i: int):
        a = self._a
        while True:
            cand = self._children_and_grandchildren(i)
            if not cand:
                break
            m_idx, is_gc = max(cand, key=lambda t: a[t[0]])
            if a[m_idx] <= a[i]:
                break
            a[i], a[m_idx] = a[m_idx], a[i]
            if is_gc:
                p = (m_idx - 1) // 2
                if a[m_idx] < a[p]:
                    a[m_idx], a[p] = a[p], a[m_idx]
                i = m_idx
            else:
                break


def self_test():
    rng = random.Random(6516)
    h = MinMaxHeap()
    ref = []
    for _ in range(3500):
        op = rng.random()
        if op < 0.55 or not ref:
            v = rng.randint(-5000, 5000)
            h.push(v)
            ref.append(v)
            ref.sort()
        elif op < 0.775:
            assert h.peek_min() == ref[0]
            assert h.pop_min() == ref.pop(0)
        else:
            assert h.peek_max() == ref[-1]
            assert h.pop_max() == ref.pop()
        assert len(h) == len(ref)
        if ref:
            assert h.peek_min() == ref[0] and h.peek_max() == ref[-1]
    # Micro-benchmark: 5000 push + 2500 pop_min + 2500 pop_max
    vals = [rng.randint(0, 100000) for _ in range(5000)]
    t0 = time.perf_counter()
    h2 = MinMaxHeap(vals)
    t1 = time.perf_counter()
    for _ in range(2500):
        h2.pop_min()
        h2.pop_max()
    t2 = time.perf_counter()
    assert len(h2) == 0
    print(f"MIN-MAX HEAP PASS: fuzz=3500 steps, build_5k_ms={(t1-t0)*1000:.2f}, drain_5k_ms={(t2-t1)*1000:.2f}")


if __name__ == "__main__":
    self_test()
