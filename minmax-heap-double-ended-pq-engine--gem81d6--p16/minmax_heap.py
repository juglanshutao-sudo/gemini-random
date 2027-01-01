#!/usr/bin/env python3
"""
P16: Min-Max Heap Double-Ended Priority Queue Engine (Atkinson et al. 1986)
O(1) peek_min/peek_max, O(log n) push/pop_min/pop_max, O(n) bottom-up build.
Batch: 20270101-gem-81d6 (gem81d6)
"""
import random
import time


class MinMaxHeap:
    def __init__(self, items=None):
        self.a = list(items) if items is not None else []
        if self.a:
            for i in range((len(self.a) - 2) // 2, -1, -1):
                self._push_down(i)

    def __len__(self) -> int:
        return len(self.a)

    @staticmethod
    def _is_min_level(i: int) -> bool:
        return ((i + 1).bit_length() - 1) % 2 == 0

    def peek_min(self):
        if not self.a:
            raise IndexError("peek_min from empty MinMaxHeap")
        return self.a[0]

    def peek_max(self):
        n = len(self.a)
        if n == 0:
            raise IndexError("peek_max from empty MinMaxHeap")
        if n == 1:
            return self.a[0]
        if n == 2:
            return self.a[1]
        return self.a[1] if self.a[1] >= self.a[2] else self.a[2]

    def push(self, val):
        self.a.append(val)
        self._push_up(len(self.a) - 1)

    def pop_min(self):
        if not self.a:
            raise IndexError("pop_min from empty MinMaxHeap")
        res = self.a[0]
        last = self.a.pop()
        if self.a:
            self.a[0] = last
            self._push_down(0)
        return res

    def pop_max(self):
        n = len(self.a)
        if n == 0:
            raise IndexError("pop_max from empty MinMaxHeap")
        if n == 1:
            return self.a.pop()
        max_idx = 1 if (n == 2 or self.a[1] >= self.a[2]) else 2
        res = self.a[max_idx]
        last = self.a.pop()
        if max_idx < len(self.a):
            self.a[max_idx] = last
            self._push_down(max_idx)
        return res

    def _push_up(self, i: int):
        if i == 0:
            return
        p = (i - 1) // 2
        if self._is_min_level(i):
            if self.a[i] > self.a[p]:
                self.a[i], self.a[p] = self.a[p], self.a[i]
                self._push_up_max(p)
            else:
                self._push_up_min(i)
        else:
            if self.a[i] < self.a[p]:
                self.a[i], self.a[p] = self.a[p], self.a[i]
                self._push_up_min(p)
            else:
                self._push_up_max(i)

    def _push_up_min(self, i: int):
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if self.a[i] < self.a[gp]:
                self.a[i], self.a[gp] = self.a[gp], self.a[i]
                i = gp
            else:
                break

    def _push_up_max(self, i: int):
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if self.a[i] > self.a[gp]:
                self.a[i], self.a[gp] = self.a[gp], self.a[i]
                i = gp
            else:
                break

    def _push_down(self, i: int):
        if self._is_min_level(i):
            self._push_down_min(i)
        else:
            self._push_down_max(i)

    def _descendants(self, i: int):
        n = len(self.a)
        c1, c2 = 2 * i + 1, 2 * i + 2
        out = []
        if c1 < n:
            out.append((c1, False))
        if c2 < n:
            out.append((c2, False))
        for gc in (2 * c1 + 1, 2 * c1 + 2, 2 * c2 + 1, 2 * c2 + 2):
            if gc < n:
                out.append((gc, True))
        return out

    def _push_down_min(self, i: int):
        while True:
            desc = self._descendants(i)
            if not desc:
                break
            m_idx, is_gc = min(desc, key=lambda x: self.a[x[0]])
            if self.a[m_idx] >= self.a[i]:
                break
            self.a[i], self.a[m_idx] = self.a[m_idx], self.a[i]
            if is_gc:
                p = (m_idx - 1) // 2
                if self.a[m_idx] > self.a[p]:
                    self.a[m_idx], self.a[p] = self.a[p], self.a[m_idx]
                i = m_idx
            else:
                break

    def _push_down_max(self, i: int):
        while True:
            desc = self._descendants(i)
            if not desc:
                break
            m_idx, is_gc = max(desc, key=lambda x: self.a[x[0]])
            if self.a[m_idx] <= self.a[i]:
                break
            self.a[i], self.a[m_idx] = self.a[m_idx], self.a[i]
            if is_gc:
                p = (m_idx - 1) // 2
                if self.a[m_idx] < self.a[p]:
                    self.a[m_idx], self.a[p] = self.a[p], self.a[m_idx]
                i = m_idx
            else:
                break


def self_test():
    rng = random.Random(20270101)
    init = [rng.randint(-500, 500) for _ in range(150)]
    h = MinMaxHeap(init)
    ref = sorted(init)
    for _ in range(3000):
        op = rng.random()
        if op < 0.45 or not ref:
            v = rng.randint(-1000, 1000)
            h.push(v)
            ref.append(v)
            ref.sort()
        elif op < 0.72:
            assert h.peek_min() == ref[0]
            assert h.pop_min() == ref.pop(0)
        else:
            assert h.peek_max() == ref[-1]
            assert h.pop_max() == ref.pop()
        assert len(h) == len(ref)
        if ref:
            assert h.peek_min() == ref[0] and h.peek_max() == ref[-1]

    # Micro-benchmark: 10,000 pushes + alternating min/max drain
    data = [rng.randint(0, 100000) for _ in range(10000)]
    t0 = time.perf_counter()
    h2 = MinMaxHeap(data)
    t1 = time.perf_counter()
    out_min, out_max = [], []
    for k in range(len(data)):
        if k % 2 == 0:
            out_min.append(h2.pop_min())
        else:
            out_max.append(h2.pop_max())
    t2 = time.perf_counter()
    assert out_min == sorted(out_min)
    assert out_max == sorted(out_max, reverse=True)
    assert out_min[-1] <= out_max[-1]
    print(f"MINMAX-HEAP SELF-TEST PASS: fuzz=3000 steps, build_10k_ms={(t1-t0)*1000:.2f}, drain_10k_ms={(t2-t1)*1000:.2f}")


if __name__ == "__main__":
    self_test()
