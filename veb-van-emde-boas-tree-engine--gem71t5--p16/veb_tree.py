#!/usr/bin/env python3
"""
P16: van Emde Boas (vEB) Tree O(log log U) Integer Predecessor/Successor Engine
Batch: 20261231-gem-71t5 (gem71t5)
"""
import random
import time


class VEBTree:
    """CLRS Ch. 20 van Emde Boas tree for integer universe [0, u)."""

    def __init__(self, u: int):
        if u < 2 or (u & (u - 1)) != 0:
            raise ValueError("Universe size u must be a power of 2 >= 2")
        self.u = u
        self.min = None
        self.max = None
        if u > 2:
            k = u.bit_length() - 1
            self._lo_bits = k // 2
            self._hi_bits = k - self._lo_bits
            self._lo_size = 1 << self._lo_bits
            self._hi_size = 1 << self._hi_bits
            self._lo_mask = self._lo_size - 1
            self.summary = None
            self.clusters = {}

    def _high(self, x: int) -> int:
        return x >> self._lo_bits

    def _low(self, x: int) -> int:
        return x & self._lo_mask

    def _index(self, hi: int, lo: int) -> int:
        return (hi << self._lo_bits) | lo

    def _get_summary(self):
        if self.summary is None:
            self.summary = VEBTree(self._hi_size)
        return self.summary

    def _get_cluster(self, hi: int):
        c = self.clusters.get(hi)
        if c is None:
            c = VEBTree(self._lo_size)
            self.clusters[hi] = c
        return c

    def member(self, x: int) -> bool:
        if x < 0 or x >= self.u or self.min is None:
            return False
        if x == self.min or x == self.max:
            return True
        if self.u == 2:
            return False
        c = self.clusters.get(self._high(x))
        return c.member(self._low(x)) if c is not None else False

    def insert(self, x: int) -> None:
        if x < 0 or x >= self.u:
            raise ValueError(f"Key {x} out of universe [0, {self.u})")
        if self.min is None:
            self.min = self.max = x
            return
        if x == self.min or x == self.max:
            return
        if x < self.min:
            x, self.min = self.min, x
        if self.u > 2:
            hi, lo = self._high(x), self._low(x)
            c = self._get_cluster(hi)
            if c.min is None:
                self._get_summary().insert(hi)
                c.min = c.max = lo
            else:
                c.insert(lo)
        if x > self.max:
            self.max = x

    def successor(self, x: int):
        if self.min is None:
            return None
        if x < self.min:
            return self.min
        if x >= self.max:
            return None
        if self.u == 2:
            return 1 if (x == 0 and self.max == 1) else None
        hi, lo = self._high(x), self._low(x)
        c = self.clusters.get(hi)
        if c is not None and c.max is not None and lo < c.max:
            return self._index(hi, c.successor(lo))
        if self.summary is None:
            return None
        succ_c = self.summary.successor(hi)
        if succ_c is None:
            return None
        return self._index(succ_c, self.clusters[succ_c].min)

    def predecessor(self, x: int):
        if self.min is None:
            return None
        if x > self.max:
            return self.max
        if x <= self.min:
            return None
        if self.u == 2:
            return 0 if (x == 1 and self.min == 0) else None
        hi, lo = self._high(x), self._low(x)
        c = self.clusters.get(hi)
        if c is not None and c.min is not None and lo > c.min:
            return self._index(hi, c.predecessor(lo))
        pred_c = self.summary.predecessor(hi) if self.summary is not None else None
        if pred_c is None:
            return self.min if x > self.min else None
        return self._index(pred_c, self.clusters[pred_c].max)

    def delete(self, x: int) -> None:
        if self.min is None or x < self.min or x > self.max:
            return
        if self.min == self.max:
            if x == self.min:
                self.min = self.max = None
            return
        if self.u == 2:
            self.min = self.max = (1 if x == 0 else 0)
            return
        if x == self.min:
            first_c = self.summary.min
            x = self._index(first_c, self.clusters[first_c].min)
            self.min = x
        hi, lo = self._high(x), self._low(x)
        c = self.clusters.get(hi)
        if c is None or not c.member(lo):
            return
        c.delete(lo)
        if c.min is None:
            del self.clusters[hi]
            self.summary.delete(hi)
            if x == self.max:
                smax = self.summary.max
                self.max = self.min if smax is None else self._index(smax, self.clusters[smax].max)
        elif x == self.max:
            self.max = self._index(hi, c.max)


def self_test() -> int:
    rng = random.Random(7116)
    U = 65536
    veb = VEBTree(U)
    ref = set()
    for _ in range(5000):
        op = rng.randrange(5)
        x = rng.randrange(U)
        if op in (0, 1):
            veb.insert(x); ref.add(x)
        elif op == 2 and ref:
            tgt = rng.choice(list(ref)) if rng.random() < 0.7 else x
            veb.delete(tgt); ref.discard(tgt)
        elif op == 3:
            got = veb.successor(x)
            cand = [v for v in ref if v > x]
            exp = min(cand) if cand else None
            assert got == exp, f"succ({x}): got {got}, exp {exp}"
        else:
            got = veb.predecessor(x)
            cand = [v for v in ref if v < x]
            exp = max(cand) if cand else None
            assert got == exp, f"pred({x}): got {got}, exp {exp}"
        assert veb.min == (min(ref) if ref else None)
        assert veb.max == (max(ref) if ref else None)

    # Benchmark 20k ops
    t0 = time.perf_counter()
    b = VEBTree(U)
    for k in range(0, 60000, 3):
        b.insert(k)
    for k in range(0, 60000, 6):
        assert b.successor(k) == (k + 3 if k + 3 < 60000 else None)
    ms = (time.perf_counter() - t0) * 1000.0
    v2 = VEBTree(2); v2.insert(0); v2.insert(1)
    assert v2.successor(-1) == 0 and v2.successor(0) == 1 and v2.successor(1) is None
    assert v2.predecessor(5) == 1 and v2.predecessor(1) == 0 and v2.predecessor(0) is None
    print(f"VEB SELF-TEST PASS: fuzz=5000 steps, final_size={len(ref)}, bench_30k_ops_ms={ms:.2f}, u2_bounds=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
