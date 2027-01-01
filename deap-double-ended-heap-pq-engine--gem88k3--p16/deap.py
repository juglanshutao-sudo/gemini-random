#!/usr/bin/env python3
"""
P16: Deap (Carlsson 1987) Double-Ended Heap Priority Queue Engine
Batch: 20270101-gem-88k3 (gem88k3)
Supports O(1) peek_min/peek_max and O(log n) insert/pop_min/pop_max.
Index 1 is an empty root; left subtree is a min-heap, right subtree is a max-heap.
"""
import argparse
import bisect
import random
import sys
import time


class Deap:
    def __init__(self):
        self._a = [None, None]  # 1-indexed; index 1 is empty dummy root

    def __len__(self) -> int:
        return len(self._a) - 2

    def is_empty(self) -> bool:
        return len(self) == 0

    @staticmethod
    def _in_max_heap(i: int) -> bool:
        # Level k = floor(log2(i)); left half of level is min-heap, right half is max-heap
        msb = 1 << (i.bit_length() - 1)
        return i >= msb + (msb >> 1)

    @staticmethod
    def _min_partner(i: int) -> int:
        msb = 1 << (i.bit_length() - 1)
        return i - (msb >> 1)

    def _max_partner(self, i: int) -> int:
        msb = 1 << (i.bit_length() - 1)
        p = i + (msb >> 1)
        if p >= len(self._a):
            p //= 2
        return p

    def _min_insert(self, i: int, val):
        while i > 2:
            parent = i // 2
            if val < self._a[parent]:
                self._a[i] = self._a[parent]
                i = parent
            else:
                break
        self._a[i] = val

    def _max_insert(self, i: int, val):
        while i > 3:
            parent = i // 2
            if val > self._a[parent]:
                self._a[i] = self._a[parent]
                i = parent
            else:
                break
        self._a[i] = val

    def insert(self, val):
        self._a.append(val)
        i = len(self._a) - 1
        if i == 2:
            return
        if self._in_max_heap(i):
            mp = self._min_partner(i)
            if val < self._a[mp]:
                self._a[i] = self._a[mp]
                self._min_insert(mp, val)
            else:
                self._max_insert(i, val)
        else:
            xp = self._max_partner(i)
            if xp >= 3 and val > self._a[xp]:
                self._a[i] = self._a[xp]
                self._max_insert(xp, val)
            else:
                self._min_insert(i, val)

    def peek_min(self):
        if self.is_empty():
            raise IndexError("peek_min from empty Deap")
        return self._a[2]

    def peek_max(self):
        if self.is_empty():
            raise IndexError("peek_max from empty Deap")
        return self._a[2] if len(self) == 1 else self._a[3]

    def pop_min(self):
        if self.is_empty():
            raise IndexError("pop_min from empty Deap")
        res = self._a[2]
        last = self._a.pop()
        if self.is_empty():
            return res
        n = len(self._a) - 1
        i = 2
        while 2 * i <= n:
            c = 2 * i
            if c + 1 <= n and self._a[c + 1] < self._a[c]:
                c += 1
            self._a[i] = self._a[c]
            i = c
        # Re-insert `last` at leaf `i` in min-heap, maintaining partner invariant
        xp = self._max_partner(i)
        if xp >= 3 and last > self._a[xp]:
            self._a[i] = self._a[xp]
            self._max_insert(xp, last)
        else:
            self._min_insert(i, last)
        return res

    def pop_max(self):
        if self.is_empty():
            raise IndexError("pop_max from empty Deap")
        if len(self) == 1:
            return self._a.pop()
        res = self._a[3]
        last = self._a.pop()
        if len(self) == 1:
            return res
        n = len(self._a) - 1
        i = 3
        while 2 * i <= n:
            c = 2 * i
            if c + 1 <= n and self._a[c + 1] > self._a[c]:
                c += 1
            self._a[i] = self._a[c]
            i = c
        # Check min-partner and its children (at most 2) for max-heap leaf `i`
        mp = self._min_partner(i)
        best = mp
        if 2 * mp <= n and self._a[2 * mp] > self._a[best]:
            best = 2 * mp
        if 2 * mp + 1 <= n and self._a[2 * mp + 1] > self._a[best]:
            best = 2 * mp + 1
        if last < self._a[best]:
            self._a[i] = self._a[best]
            self._min_insert(best, last)
        else:
            self._max_insert(i, last)
        return res


def self_test() -> int:
    rng = random.Random(88016)
    d = Deap()
    ref = []
    for _ in range(3000):
        op = rng.random()
        if op < 0.55 or not ref:
            v = rng.randint(-5000, 5000)
            d.insert(v)
            bisect.insort(ref, v)
        elif op < 0.78:
            assert d.peek_min() == ref[0]
            assert d.pop_min() == ref.pop(0)
        else:
            assert d.peek_max() == ref[-1]
            assert d.pop_max() == ref.pop()
        assert len(d) == len(ref)
        if ref:
            assert d.peek_min() == ref[0]
            assert d.peek_max() == ref[-1]
    while ref:
        assert d.pop_min() == ref.pop(0)
    assert d.is_empty()

    # Micro-benchmark: 5,000 inserts + 2,500 pop_min + 2,500 pop_max
    t0 = time.perf_counter()
    for v in [rng.randrange(100000) for _ in range(5000)]:
        d.insert(v)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for i in range(5000):
        d.pop_min() if i % 2 == 0 else d.pop_max()
    t_pop = (time.perf_counter() - t1) * 1000.0
    print(f"DEAP SELF-TEST PASS: fuzz=3000 steps, ins_5k_ms={t_ins:.2f}, pop_5k_ms={t_pop:.2f}")
    return 0


def run_demo() -> int:
    d = Deap()
    sample = [42, 7, 19, 88, 3, 55, 12]
    for v in sample:
        d.insert(v)
    print(f"Inserted {sample} -> min={d.peek_min()}, max={d.peek_max()}, len={len(d)}")
    print(f"pop_min={d.pop_min()}, pop_max={d.pop_max()}, remaining len={len(d)}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Deap Double-Ended Heap Engine")
    ap.add_argument("--self-test", action="store_true", help="Run randomized fuzz test and micro-benchmark")
    args = ap.parse_args()
    sys.exit(self_test() if args.self_test else run_demo())
