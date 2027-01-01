#!/usr/bin/env python3
"""Dutton (1993) Weak Heap Priority Queue & WeakHeapSort Engine (Exact Comparison Analysis)."""
import heapq, math, random

class WeakHeapSortCounter:
    """In-place Max-Weak-Heap & WeakHeapSort (Dutton, BIT 1993) with exact comparison count."""
    def __init__(self, arr):
        self.a = list(arr)
        self.n = len(self.a)
        self.r = [0] * self.n
        self.comps = 0

    def _distinguished_ancestor(self, j: int) -> int:
        while (j & 1) == self.r[j >> 1]:
            j >>= 1
        return j >> 1

    def _join(self, i: int, j: int) -> bool:
        self.comps += 1
        if self.a[i] < self.a[j]:
            self.a[i], self.a[j] = self.a[j], self.a[i]
            self.r[j] ^= 1
            return False
        return True

    def _merge_forest(self, m: int):
        if m <= 1:
            return
        x = 1
        while (2 * x + self.r[x]) < m:
            x = 2 * x + self.r[x]
        while x > 0:
            self._join(0, x)
            x >>= 1

    def sort(self):
        n = self.n
        if n <= 1:
            return self.a, self.comps
        # Bottom-up weak-heap construction: exactly n - 1 comparisons
        for j in range(n - 1, 0, -1):
            self._join(self._distinguished_ancestor(j), j)
        build_comps = self.comps
        assert build_comps == n - 1, f"Weak-heap build must take exactly n-1={n-1} comps, got {build_comps}"
        # Extraction phase
        for m in range(n - 1, 1, -1):
            self.a[0], self.a[m] = self.a[m], self.a[0]
            self._merge_forest(m)
        self.a[0], self.a[1] = self.a[1], self.a[0]
        return self.a, self.comps


class WeakHeapMinPQ:
    """Dynamic Min-Weak-Heap Priority Queue supporting push, pop, peek, and replace."""
    def __init__(self):
        self.a = []
        self.r = []

    def __len__(self):
        return len(self.a)

    def peek(self):
        if not self.a:
            raise IndexError("peek from empty WeakHeapMinPQ")
        return self.a[0]

    def _distinguished_ancestor(self, j: int) -> int:
        while (j & 1) == self.r[j >> 1]:
            j >>= 1
        return j >> 1

    def _join_min(self, i: int, j: int) -> bool:
        if self.a[j] < self.a[i]:
            self.a[i], self.a[j] = self.a[j], self.a[i]
            self.r[j] ^= 1
            return False
        return True

    def push(self, x):
        j = len(self.a)
        self.a.append(x)
        self.r.append(0)
        if j == 0:
            return
        if (j & 1) == 0:
            self.r[j >> 1] = 0
        while j > 0:
            i = self._distinguished_ancestor(j)
            if self._join_min(i, j):
                break
            j = i

    def _sift_down_root(self):
        n = len(self.a)
        if n <= 1:
            return
        x = 1
        while (2 * x + self.r[x]) < n:
            x = 2 * x + self.r[x]
        while x > 0:
            self._join_min(0, x)
            x >>= 1

    def pop(self):
        if not self.a:
            raise IndexError("pop from empty WeakHeapMinPQ")
        top = self.a[0]
        last = self.a.pop()
        self.r.pop()
        if self.a:
            self.a[0] = last
            self._sift_down_root()
        return top

    def replace(self, x):
        if not self.a:
            raise IndexError("replace on empty WeakHeapMinPQ")
        top = self.a[0]
        self.a[0] = x
        self._sift_down_root()
        return top


def binary_heapsort_comps(arr):
    a = list(arr)
    n = len(a)
    comps = 0
    def sift(start, end):
        nonlocal comps
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end:
                comps += 1
                if a[child] < a[child + 1]:
                    child += 1
            comps += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break
    for start in range((n - 2) // 2, -1, -1):
        sift(start, n - 1)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift(0, end - 1)
    return a, comps


def _self_test():
    rng = random.Random(9716)
    # 1. Exact Dutton (1993) upper bound check across sizes
    for n in [1, 2, 7, 16, 63, 256, 1000]:
        data = [rng.randint(-10000, 10000) for _ in range(n)]
        wh_sorted, wh_c = WeakHeapSortCounter(data).sort()
        bh_sorted, bh_c = binary_heapsort_comps(data)
        expected = sorted(data)
        assert wh_sorted == expected and bh_sorted == expected
        if n >= 2:
            k = math.ceil(math.log2(n))
            dutton_bound = n * k - (1 << k) + n - 1
            assert wh_c <= dutton_bound, f"n={n}: {wh_c} > {dutton_bound}"

    # 2. 3,000-step randomized fuzz test WeakHeapMinPQ vs Python heapq
    pq = WeakHeapMinPQ()
    ref = []
    for _ in range(3000):
        op = rng.random()
        if not ref or op < 0.52:
            v = rng.randint(-5000, 5000)
            pq.push(v); heapq.heappush(ref, v)
        elif op < 0.85:
            assert pq.pop() == heapq.heappop(ref)
        else:
            v = rng.randint(-5000, 5000)
            assert pq.replace(v) == heapq.heapreplace(ref, v)
        if ref:
            assert pq.peek() == ref[0]
        assert len(pq) == len(ref)
    while ref:
        assert pq.pop() == heapq.heappop(ref)

    # 3. Comparison savings benchmark at n=1000
    data1000 = [rng.randint(0, 100000) for _ in range(1000)]
    _, wh_1000 = WeakHeapSortCounter(data1000).sort()
    _, bh_1000 = binary_heapsort_comps(data1000)
    saving_pct = (bh_1000 - wh_1000) / bh_1000 * 100.0
    assert wh_1000 < bh_1000
    print(f"WEAKHEAP_SELFTEST_PASS n=1000 weak_comps={wh_1000} binheap_comps={bh_1000} saving={saving_pct:.2f}% fuzz_steps=3000")

if __name__ == "__main__":
    _self_test()
