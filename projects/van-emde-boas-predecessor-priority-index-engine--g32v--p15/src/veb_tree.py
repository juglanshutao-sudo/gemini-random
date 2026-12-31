"""Recursive van Emde Boas (vEB) Tree for integer universe [0, 2^k).

Supports O(log log U) insert, delete, member, successor, predecessor and O(1) min/max.
"""
from __future__ import annotations
from typing import Dict, Optional


class VEBTree:
    def __init__(self, universe_bits: int):
        if universe_bits < 1:
            raise ValueError("universe_bits must be >= 1")
        self.bits = universe_bits
        self.u = 1 << universe_bits
        self.min: Optional[int] = None
        self.max: Optional[int] = None
        self.low_bits = universe_bits // 2
        self.high_bits = universe_bits - self.low_bits
        self.low_mask = (1 << self.low_bits) - 1
        self.summary: Optional[VEBTree] = None
        self.clusters: Dict[int, VEBTree] = {}

    def _high(self, x: int) -> int:
        return x >> self.low_bits

    def _low(self, x: int) -> int:
        return x & self.low_mask

    def _index(self, h: int, l: int) -> int:
        return (h << self.low_bits) | l

    def _check(self, x: int) -> None:
        if not (0 <= x < self.u):
            raise ValueError(f"Key {x} out of universe [0, {self.u})")

    def member(self, x: int) -> bool:
        self._check(x)
        if x == self.min or x == self.max:
            return True
        if self.bits == 1 or self.min is None:
            return False
        h = self._high(x)
        c = self.clusters.get(h)
        return c.member(self._low(x)) if c is not None else False

    def insert(self, x: int) -> None:
        self._check(x)
        if self.min is None:
            self.min = self.max = x
            return
        if x == self.min or x == self.max:
            return
        if x < self.min:
            x, self.min = self.min, x
        if self.bits > 1:
            h, l = self._high(x), self._low(x)
            c = self.clusters.get(h)
            if c is None:
                c = VEBTree(self.low_bits)
                self.clusters[h] = c
            if c.min is None:
                if self.summary is None:
                    self.summary = VEBTree(self.high_bits)
                self.summary.insert(h)
                c.min = c.max = l
            else:
                c.insert(l)
        if x > self.max:
            self.max = x

    def successor(self, x: int) -> Optional[int]:
        if self.min is None or x >= self.max:
            return None
        if x < self.min:
            return self.min
        if self.bits == 1:
            return 1 if (x == 0 and self.max == 1) else None
        h, l = self._high(x), self._low(x)
        c = self.clusters.get(h)
        if c is not None and c.max is not None and l < c.max:
            offset = c.successor(l)
            return self._index(h, offset)
        if self.summary is None:
            return None
        succ_cluster = self.summary.successor(h)
        if succ_cluster is None:
            return None
        return self._index(succ_cluster, self.clusters[succ_cluster].min)

    def predecessor(self, x: int) -> Optional[int]:
        if self.min is None or x <= self.min:
            return None
        if x > self.max:
            return self.max
        if self.bits == 1:
            return 0 if (x == 1 and self.min == 0) else None
        h, l = self._high(x), self._low(x)
        c = self.clusters.get(h)
        if c is not None and c.min is not None and l > c.min:
            offset = c.predecessor(l)
            return self._index(h, offset)
        if self.summary is None:
            return self.min if x > self.min else None
        pred_cluster = self.summary.predecessor(h)
        if pred_cluster is None:
            return self.min if x > self.min else None
        return self._index(pred_cluster, self.clusters[pred_cluster].max)

    def delete(self, x: int) -> None:
        self._check(x)
        if self.min is None:
            return
        if self.min == self.max:
            if x == self.min:
                self.min = self.max = None
            return
        if self.bits == 1:
            if x == 0 and self.min == 0:
                self.min = 1
            elif x == 1 and self.max == 1:
                self.max = 0
            return
        if x == self.min:
            if self.summary is None or self.summary.min is None:
                self.min = self.max
                return
            first_c = self.summary.min
            x = self._index(first_c, self.clusters[first_c].min)
            self.min = x
        h, l = self._high(x), self._low(x)
        c = self.clusters.get(h)
        if c is not None:
            c.delete(l)
            if c.min is None:
                del self.clusters[h]
                if self.summary is not None:
                    self.summary.delete(h)
        if x == self.max:
            if self.summary is None or self.summary.max is None:
                self.max = self.min
            else:
                last_c = self.summary.max
                self.max = self._index(last_c, self.clusters[last_c].max)
