#!/usr/bin/env python3
"""
P16: Disjoint Sparse Table — O(n log n) Build, O(1) Arbitrary Associative Range Query Engine
Batch: 20261231-gem-69r3 (gem69r3)
Supports non-idempotent associative operations (sum, product mod M, affine composition, xor, gcd, min).
"""
import math
import operator
import random
import time


class DisjointSparseTable:
    def __init__(self, arr, op):
        if not arr:
            raise ValueError("Input array must be non-empty")
        self.n = len(arr)
        self.op = op
        # Pad to power of 2 (at least 2)
        self.size = 1
        while self.size < max(2, self.n):
            self.size <<= 1
        self.levels = self.size.bit_length() - 1
        padded = list(arr) + [arr[-1]] * (self.size - self.n)
        self.base = padded
        self.table = [[None] * self.size for _ in range(self.levels)]
        for lvl in range(self.levels):
            half = 1 << lvl
            block = half << 1
            row = self.table[lvl]
            for mid in range(half, self.size, block):
                # Left suffix products ending at mid - 1
                row[mid - 1] = padded[mid - 1]
                for i in range(mid - 2, mid - half - 1, -1):
                    row[i] = op(padded[i], row[i + 1])
                # Right prefix products starting at mid
                row[mid] = padded[mid]
                for i in range(mid + 1, mid + half):
                    row[i] = op(row[i - 1], padded[i])

    def query(self, l: int, r: int):
        """Inclusive range query [l, r] in O(1) time (1 semigroup op for l < r)."""
        if not (0 <= l <= r < self.n):
            raise IndexError(f"Invalid range [{l}, {r}] for length {self.n}")
        if l == r:
            return self.base[l]
        lvl = (l ^ r).bit_length() - 1
        row = self.table[lvl]
        return self.op(row[l], row[r])


def _affine_compose(f, g, mod=1_000_000_007):
    # (g o f)(x) = g_a * (f_a * x + f_b) + g_b  (non-commutative associative!)
    fa, fb = f
    ga, gb = g
    return ((ga * fa) % mod, (ga * fb + gb) % mod)


def self_test():
    rng = random.Random(6916)
    n = 137  # non-power-of-two length
    arr = [rng.randint(1, 1000) for _ in range(n)]
    ops = [
        ("sum", operator.add, arr),
        ("min", min, arr),
        ("xor", operator.xor, arr),
        ("gcd", math.gcd, arr),
        ("affine_noncomm", _affine_compose, [(rng.randint(1, 999), rng.randint(0, 999)) for _ in range(n)]),
    ]
    total_q = 0
    for name, op, data in ops:
        dst = DisjointSparseTable(data, op)
        for _ in range(600):
            l = rng.randrange(n)
            r = rng.randrange(l, n)
            got = dst.query(l, r)
            exp = data[l]
            for i in range(l + 1, r + 1):
                exp = op(exp, data[i])
            assert got == exp, f"Mismatch in {name} [{l},{r}]: {got} != {exp}"
            total_q += 1

    # Micro-benchmark: 10,000 O(1) sum queries on n=4096
    big = [rng.randint(0, 10000) for _ in range(4096)]
    t0 = time.perf_counter()
    dst_big = DisjointSparseTable(big, operator.add)
    build_ms = (time.perf_counter() - t0) * 1000
    qs = [(a, b) if a <= b else (b, a) for a, b in ((rng.randrange(4096), rng.randrange(4096)) for _ in range(10000))]
    t1 = time.perf_counter()
    s = 0
    for l, r in qs:
        s ^= dst_big.query(l, r)
    query_ms = (time.perf_counter() - t1) * 1000
    print(f"DST SELF-TEST PASS: fuzz={total_q} queries (5 monoids incl. non-comm affine), build_4096_ms={build_ms:.2f}, query_10k_ms={query_ms:.2f}, chk={s}")


if __name__ == "__main__":
    self_test()
