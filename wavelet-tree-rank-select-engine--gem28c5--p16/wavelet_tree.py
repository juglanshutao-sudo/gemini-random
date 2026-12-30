#!/usr/bin/env python3
"""Wavelet Tree Static Sequence Engine: O(log sigma) access, rank, select, and range_quantile (Batch 28 P16, V3)."""
import argparse, random, sys
from typing import List, Optional


class _Node:
    __slots__ = ("lo", "hi", "pref", "left", "right")

    def __init__(self, arr: List[int], lo: int, hi: int):
        self.lo = lo
        self.hi = hi
        self.pref: List[int] = [0]
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None
        if lo == hi or not arr:
            return
        mid = (lo + hi) // 2
        l_arr: List[int] = []
        r_arr: List[int] = []
        cnt = 0
        for x in arr:
            if x <= mid:
                cnt += 1
                l_arr.append(x)
            else:
                r_arr.append(x)
            self.pref.append(cnt)
        if l_arr:
            self.left = _Node(l_arr, lo, mid)
        if r_arr:
            self.right = _Node(r_arr, mid + 1, hi)


class WaveletTree:
    """Static Wavelet Tree supporting O(log sigma) access, rank, select, range_count_leq, and range_quantile."""

    def __init__(self, data: List[int]):
        self.n = len(data)
        if not data:
            self.lo = 0
            self.hi = 0
            self.root = None
            return
        self.lo = min(data)
        self.hi = max(data)
        self.root = _Node(data, self.lo, self.hi)

    def access(self, idx: int) -> int:
        if idx < 0 or idx >= self.n or self.root is None:
            raise IndexError("index out of range")
        node = self.root
        pos = idx
        while node.lo < node.hi:
            go_left = (node.pref[pos + 1] - node.pref[pos]) == 1
            if go_left:
                pos = node.pref[pos]
                node = node.left
            else:
                pos = pos - node.pref[pos]
                node = node.right
        return node.lo

    def rank(self, c: int, r: int) -> int:
        """Count occurrences of symbol c in prefix data[0:r] (exclusive of r)."""
        if r <= 0 or self.root is None or c < self.lo or c > self.hi:
            return 0
        r = min(r, self.n)
        node = self.root
        while node is not None and node.lo < node.hi:
            mid = (node.lo + node.hi) // 2
            if c <= mid:
                r = node.pref[r]
                node = node.left
            else:
                r = r - node.pref[r]
                node = node.right
        return r if node is not None else 0

    def select(self, c: int, k: int) -> int:
        """Return 0-based index of k-th (1-indexed) occurrence of c, or -1 if fewer than k exist."""
        if k <= 0 or self.rank(c, self.n) < k:
            return -1
        lo, hi = 1, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.rank(c, mid) >= k:
                hi = mid
            else:
                lo = mid + 1
        return lo - 1

    def range_quantile(self, l: int, r: int, k: int) -> int:
        """Return k-th smallest (1-indexed) element in slice data[l:r]."""
        if l < 0 or r > self.n or l >= r or k < 1 or k > (r - l) or self.root is None:
            raise ValueError("invalid range_quantile arguments")
        node = self.root
        while node.lo < node.hi:
            in_left = node.pref[r] - node.pref[l]
            if k <= in_left:
                l = node.pref[l]
                r = node.pref[r]
                node = node.left
            else:
                k -= in_left
                l = l - node.pref[l]
                r = r - node.pref[r]
                node = node.right
        return node.lo

    def range_count_leq(self, l: int, r: int, val: int) -> int:
        """Count elements <= val in slice data[l:r] with strict bounds validation."""
        if l < 0 or r > self.n:
            raise ValueError(f"slice bounds ({l}, {r}) out of range [0, {self.n}]")
        if l >= r or self.root is None or val < self.lo:
            return 0
        if val >= self.hi:
            return r - l
        node = self.root
        ans = 0
        while node is not None:
            if node.lo == node.hi:
                if node.lo <= val:
                    ans += (r - l)
                break
            mid = (node.lo + node.hi) // 2
            if val <= mid:
                l = node.pref[l]
                r = node.pref[r]
                node = node.left
            else:
                ans += node.pref[r] - node.pref[l]
                l = l - node.pref[l]
                r = r - node.pref[r]
                node = node.right
        return ans


def run_self_test() -> int:
    rng = random.Random(2816)
    data = [rng.randint(-20, 40) for _ in range(300)]
    wt = WaveletTree(data)

    for i in range(len(data)):
        assert wt.access(i) == data[i], f"access mismatch at {i}"

    for _ in range(600):
        c = rng.randint(-25, 45)
        r = rng.randint(0, len(data))
        expected = sum(1 for x in data[:r] if x == c)
        assert wt.rank(c, r) == expected, f"rank mismatch c={c}, r={r}"

    for _ in range(400):
        c = rng.choice(data)
        occ = [i for i, x in enumerate(data) if x == c]
        k = rng.randint(1, len(occ) + 1)
        exp = occ[k - 1] if k <= len(occ) else -1
        assert wt.select(c, k) == exp, f"select mismatch c={c}, k={k}"

    for _ in range(600):
        l = rng.randint(0, len(data) - 1)
        r = rng.randint(l + 1, len(data))
        k = rng.randint(1, r - l)
        assert wt.range_quantile(l, r, k) == sorted(data[l:r])[k - 1], f"quantile mismatch ({l},{r},{k})"
        v = rng.randint(-25, 45)
        assert wt.range_count_leq(l, r, v) == sum(1 for x in data[l:r] if x <= v), f"leq mismatch ({l},{r},{v})"

    # Bounds validation regression checks (V3)
    for bad_l, bad_r in [(-1, 3), (0, 301), (-2, 3)]:
        raised = False
        try:
            wt.range_count_leq(bad_l, bad_r, 10)
        except ValueError:
            raised = True
        assert raised, f"range_count_leq({bad_l}, {bad_r}) must raise ValueError"

    assert WaveletTree([]).rank(0, 0) == 0
    wt_const = WaveletTree([7, 7, 7, 7])
    assert wt_const.access(2) == 7 and wt_const.rank(7, 3) == 3 and wt_const.range_quantile(1, 4, 2) == 7

    print("[PASS] wavelet_tree self-test passed (1,900+ differential queries + strict bounds validation).")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    sys.exit(run_self_test())
