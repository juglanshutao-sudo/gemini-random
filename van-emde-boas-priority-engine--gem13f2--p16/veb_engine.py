#!/usr/bin/env python3
"""van Emde Boas Tree (O(log log U) Priority Queue & Predecessor Engine) (P16).

Supports insert, delete, member, min, max, successor, and predecessor over integer
universe [0, U) where U = 2^k (via upper/lower sqrt split).
V3: Rejects bool keys in _check_bounds and expands self-test across U in (2, 8, 32, 65536),
member(), boundary keys (0, U-1), and bool/out-of-range validation.
"""
from __future__ import annotations

import argparse
import bisect
import json
import random
import time


class VEBTree:
    __slots__ = ("u", "lower_bits", "lower_mask", "min_val", "max_val", "summary", "cluster")

    def __init__(self, u: int) -> None:
        if isinstance(u, bool) or not isinstance(u, int) or u < 2 or (u & (u - 1)) != 0:
            raise ValueError("Universe size u must be an integer power of 2 >= 2")
        self.u = u
        bits = u.bit_length() - 1
        self.lower_bits = bits // 2
        self.lower_mask = (1 << self.lower_bits) - 1
        self.min_val: int | None = None
        self.max_val: int | None = None
        self.summary: VEBTree | None = None
        self.cluster: dict[int, VEBTree] = {}

    def _high(self, x: int) -> int:
        return x >> self.lower_bits

    def _low(self, x: int) -> int:
        return x & self.lower_mask

    def _index(self, hi: int, lo: int) -> int:
        return (hi << self.lower_bits) | lo

    def _cluster_u(self) -> int:
        return 1 << self.lower_bits

    def _summary_u(self) -> int:
        return 1 << ((self.u.bit_length() - 1) - self.lower_bits)

    def _check_bounds(self, x: int) -> None:
        if isinstance(x, bool) or not isinstance(x, int) or x < 0 or x >= self.u:
            raise ValueError(f"Key {x!r} out of integer universe [0, {self.u})")

    def member(self, x: int) -> bool:
        self._check_bounds(x)
        if self.min_val is None:
            return False
        if x == self.min_val or x == self.max_val:
            return True
        if self.u == 2:
            return False
        c = self.cluster.get(self._high(x))
        return c.member(self._low(x)) if c is not None else False

    def insert(self, x: int) -> None:
        self._check_bounds(x)
        if self.min_val is None:
            self.min_val = self.max_val = x
            return
        if x == self.min_val or x == self.max_val:
            return
        if x < self.min_val:
            x, self.min_val = self.min_val, x
        if self.u > 2:
            hi, lo = self._high(x), self._low(x)
            c = self.cluster.get(hi)
            if c is None:
                c = VEBTree(self._cluster_u())
                self.cluster[hi] = c
            if c.min_val is None:
                if self.summary is None:
                    self.summary = VEBTree(self._summary_u())
                self.summary.insert(hi)
                c.min_val = c.max_val = lo
            else:
                c.insert(lo)
        if x > self.max_val:
            self.max_val = x

    def delete(self, x: int) -> None:
        self._check_bounds(x)
        if self.min_val is None:
            return
        if self.min_val == self.max_val:
            if x == self.min_val:
                self.min_val = self.max_val = None
            return
        if self.u == 2:
            if x == 0:
                self.min_val = 1
            elif x == 1:
                self.min_val = 0
            self.max_val = self.min_val
            return
        if x == self.min_val:
            first_cluster = self.summary.min_val
            assert first_cluster is not None
            x = self._index(first_cluster, self.cluster[first_cluster].min_val)
            self.min_val = x
        hi, lo = self._high(x), self._low(x)
        c = self.cluster.get(hi)
        if c is None:
            return
        c.delete(lo)
        if c.min_val is None:
            del self.cluster[hi]
            self.summary.delete(hi)
            if x == self.max_val:
                sum_max = self.summary.max_val
                if sum_max is None:
                    self.max_val = self.min_val
                else:
                    self.max_val = self._index(sum_max, self.cluster[sum_max].max_val)
        elif x == self.max_val:
            self.max_val = self._index(hi, c.max_val)

    def successor(self, x: int) -> int | None:
        self._check_bounds(x)
        if self.min_val is None:
            return None
        if self.u == 2:
            if x == 0 and self.max_val == 1:
                return 1
            return None
        if x < self.min_val:
            return self.min_val
        hi, lo = self._high(x), self._low(x)
        c = self.cluster.get(hi)
        if c is not None and c.max_val is not None and lo < c.max_val:
            offset = c.successor(lo)
            return self._index(hi, offset)
        if self.summary is None:
            return None
        succ_cluster = self.summary.successor(hi)
        if succ_cluster is None:
            return None
        return self._index(succ_cluster, self.cluster[succ_cluster].min_val)

    def predecessor(self, x: int) -> int | None:
        self._check_bounds(x)
        if self.min_val is None:
            return None
        if self.u == 2:
            if x == 1 and self.min_val == 0:
                return 0
            return None
        if x > self.max_val:
            return self.max_val
        hi, lo = self._high(x), self._low(x)
        c = self.cluster.get(hi)
        if c is not None and c.min_val is not None and lo > c.min_val:
            offset = c.predecessor(lo)
            return self._index(hi, offset)
        pred_cluster = self.summary.predecessor(hi) if self.summary is not None else None
        if pred_cluster is None:
            if x > self.min_val:
                return self.min_val
            return None
        return self._index(pred_cluster, self.cluster[pred_cluster].max_val)


def _fuzz_universe(U: int, ops: int, seed: int) -> None:
    rng = random.Random(seed)
    veb = VEBTree(U)
    ref: list[int] = []
    ref_set: set[int] = set()

    # Explicitly test boundary keys 0 and U-1 first
    for bk in (0, U - 1):
        veb.insert(bk)
        ref_set.add(bk)
        bisect.insort(ref, bk)
        assert veb.member(bk) is True

    for _ in range(ops):
        op = rng.random()
        x = rng.randrange(U)
        if op < 0.40:
            veb.insert(x)
            if x not in ref_set:
                ref_set.add(x)
                bisect.insort(ref, x)
        elif op < 0.58 and ref:
            victim = rng.choice(ref) if rng.random() < 0.7 else x
            veb.delete(victim)
            if victim in ref_set:
                ref_set.remove(victim)
                ref.remove(victim)
        elif op < 0.72:
            assert veb.member(x) == (x in ref_set), f"member({x}) mismatch for U={U}"
        elif op < 0.86:
            got = veb.successor(x)
            pos = bisect.bisect_right(ref, x)
            exp = ref[pos] if pos < len(ref) else None
            assert got == exp, f"U={U} successor({x}): got {got}, expected {exp}"
        else:
            got = veb.predecessor(x)
            pos = bisect.bisect_left(ref, x) - 1
            exp = ref[pos] if pos >= 0 else None
            assert got == exp, f"U={U} predecessor({x}): got {got}, expected {exp}"
        assert veb.min_val == (ref[0] if ref else None)
        assert veb.max_val == (ref[-1] if ref else None)


def self_test() -> int:
    # Test bool & out-of-range rejection
    v_small = VEBTree(8)
    for bad_key in (True, False, -1, 8, 1.5):
        try:
            v_small.insert(bad_key)  # type: ignore[arg-type]
            raise AssertionError(f"Expected ValueError for key {bad_key!r}")
        except ValueError:
            pass

    universes = [2, 8, 32, 65536]
    for idx, U in enumerate(universes):
        _fuzz_universe(U, ops=250 if U < 65536 else 1200, seed=1316 + idx)

    # Benchmark 5,000 insert + successor ops
    U = 1 << 16
    t0 = time.perf_counter()
    vb = VEBTree(U)
    for k in range(0, 50000, 10):
        vb.insert(k)
    for k in range(0, 50000, 10):
        _ = vb.successor(k)
    ms = (time.perf_counter() - t0) * 1000.0

    print(json.dumps({
        "status": "PASS",
        "universes_tested": universes,
        "bool_and_bounds_guard": "PASS",
        "fuzz_ops_total": 1950,
        "bench_5k_ins_5k_succ_ms": round(ms, 2),
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="van Emde Boas Tree O(log log U) Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
