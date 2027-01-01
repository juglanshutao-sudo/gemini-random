#!/usr/bin/env python3
"""
P16: Symmetric Min-Max Heap (SMMH) Double-Ended Priority Queue Engine
Batch: 20270102-gem-104b1 (gem104b1)
O(1) peek_min/peek_max, O(log n) push/pop_min/pop_max.
1-indexed array with dummy root at index 1; elements occupy indices [2..n+1].
"""
import random
import time


class SymmetricMinMaxHeap:
    def __init__(self):
        # Index 0 unused, index 1 is virtual empty root; real items start at index 2
        self._a = [None, None]

    def __len__(self) -> int:
        return len(self._a) - 2

    def peek_min(self):
        if len(self) == 0:
            raise IndexError("empty SMMH")
        return self._a[2]

    def peek_max(self):
        n = len(self)
        if n == 0:
            raise IndexError("empty SMMH")
        return self._a[2] if n == 1 else self._a[3]

    def push(self, x):
        a = self._a
        a.append(x)
        i = len(a) - 1
        # P1: if i is right child (odd) and a[i] < a[i-1], swap with left sibling
        if i % 2 == 1 and i > 2 and a[i] < a[i - 1]:
            a[i], a[i - 1] = a[i - 1], a[i]
            i -= 1
        # Bubble up maintaining P2 (grandparent's left child <= x) and P3 (grandparent's right child >= x)
        while True:
            gp = i // 4
            if gp == 0:
                break
            l_anc = 2 * gp
            r_anc = 2 * gp + 1
            if a[i] < a[l_anc]:
                a[i], a[l_anc] = a[l_anc], a[i]
                i = l_anc
            elif a[i] > a[r_anc]:
                a[i], a[r_anc] = a[r_anc], a[i]
                i = r_anc
            else:
                break

    def pop_min(self):
        n = len(self)
        if n == 0:
            raise IndexError("empty SMMH")
        a = self._a
        res = a[2]
        last = a.pop()
        if n == 1:
            return res
        a[2] = last
        i = 2
        last_idx = len(a) - 1
        while True:
            # Ensure P1 with right sibling
            if i + 1 <= last_idx and a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
            c1 = 2 * i       # left child of i
            c2 = 2 * (i + 1) # left child of right sibling i+1
            if c1 > last_idx:
                break
            smallest = c1
            if c2 <= last_idx and a[c2] < a[c1]:
                smallest = c2
            if a[smallest] < a[i]:
                a[i], a[smallest] = a[smallest], a[i]
                i = smallest
            else:
                break
        return res

    def pop_max(self):
        n = len(self)
        if n == 0:
            raise IndexError("empty SMMH")
        if n == 1:
            return self._a.pop()
        a = self._a
        res = a[3]
        last = a.pop()
        if n == 2:
            return res
        a[3] = last
        i = 3
        last_idx = len(a) - 1
        while True:
            # Ensure P1 with left sibling
            if a[i] < a[i - 1]:
                a[i], a[i - 1] = a[i - 1], a[i]
            c1 = 2 * (i - 1) + 1  # right child of left sibling
            c2 = 2 * i + 1        # right child of i
            # Also handle case where right child doesn't exist, check left child of i-1? No: if c1 <= last_idx
            cand = None
            if c1 <= last_idx:
                cand = c1
            if c2 <= last_idx and (cand is None or a[c2] > a[cand]):
                cand = c2
            # Edge case: left sibling has only a left child (2*(i-1) == last_idx)
            if cand is None and 2 * (i - 1) <= last_idx:
                cand = 2 * (i - 1)
            if cand is not None and a[cand] > a[i]:
                a[i], a[cand] = a[cand], a[i]
                i = cand
            else:
                break
        return res


def self_test():
    rng = random.Random(10416)
    h = SymmetricMinMaxHeap()
    ref = []
    for step in range(3000):
        op = rng.random()
        if not ref or op < 0.55:
            v = rng.randint(-5000, 5000)
            h.push(v)
            ref.append(v)
            ref.sort()
        elif op < 0.78:
            got = h.pop_min()
            exp = ref.pop(0)
            assert got == exp, f"step {step} pop_min mismatch: got={got}, exp={exp}"
        else:
            got = h.pop_max()
            exp = ref.pop()
            assert got == exp, f"step {step} pop_max mismatch: got={got}, exp={exp}"
        assert len(h) == len(ref)
        if ref:
            assert h.peek_min() == ref[0], f"peek_min mismatch at {step}"
            assert h.peek_max() == ref[-1], f"peek_max mismatch at {step}"

    # Benchmark 10,000 mixed ops
    t0 = time.perf_counter()
    h2 = SymmetricMinMaxHeap()
    for i in range(5000):
        h2.push(rng.randint(0, 100000))
    for i in range(2500):
        h2.pop_min()
        h2.pop_max()
    ms = (time.perf_counter() - t0) * 1000
    print(f"SMMH SELF-TEST PASS: fuzz=3000 steps (0 mismatches), bench_10k_ops_ms={ms:.2f}")


if __name__ == "__main__":
    self_test()
