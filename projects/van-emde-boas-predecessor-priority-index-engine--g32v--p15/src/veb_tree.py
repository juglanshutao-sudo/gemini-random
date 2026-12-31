"""Recursive van Emde Boas (vEB) Tree for integer universe [0, 2^k) (V2 Hardened)."""
from __future__ import annotations
from typing import Dict, Optional


class VEBTree:
    def __init__(self, universe_bits: int):
        if isinstance(universe_bits, bool) or not isinstance(universe_bits, int) or universe_bits < 1:
            raise ValueError("universe_bits must be an integer >= 1")
        self.bits = universe_bits
        self.u = 1 << universe_bits
        self.min: Optional[int] = None
        self.max: Optional[int] = None
        self._size = 0
        self.low_bits = universe_bits // 2
        self.high_bits = universe_bits - self.low_bits
        self.low_mask = (1 << self.low_bits) - 1
        self.summary: Optional[VEBTree] = None
        self.clusters: Dict[int, VEBTree] = {}

    def __len__(self) -> int:
        return self._size

    def __contains__(self, x: int) -> bool:
        return self.member(x)

    def _high(self, x: int) -> int:
        return x >> self.low_bits

    def _low(self, x: int) -> int:
        return x & self.low_mask

    def _index(self, h: int, l: int) -> int:
        return (h << self.low_bits) | l

    def _check(self, x: int) -> None:
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError(f"Key must be int, got {type(x).__name__}")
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

    def insert(self, x: int) -> bool:
        self._check(x)
        if self.min is None:
            self.min = self.max = x
            self._size = 1
            return True
        if x == self.min or x == self.max:
            return False
        inserted = False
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
                c._size = 1
                inserted = True
            else:
                inserted = c.insert(l)
        else:
            inserted = True
        if x > self.max:
            self.max = x
        if inserted:
            self._size += 1
        return inserted

    def successor(self, x: int) -> Optional[int]:
        self._check(x)
        if self.min is None or x >= self.max:
            return None
        if x < self.min:
            return self.min
        if self.bits == 1:
            return 1 if (x == 0 and self.max == 1) else None
        h, l = self._high(x), self._low(x)
        c = self.clusters.get(h)
        if c is not None and c.max is not None and l < c.max:
            return self._index(h, c.successor(l))
        if self.summary is None:
            return None
        succ_cluster = self.summary.successor(h)
        if succ_cluster is None:
            return None
        return self._index(succ_cluster, self.clusters[succ_cluster].min)

    def predecessor(self, x: int) -> Optional[int]:
        self._check(x)
        if self.min is None or x <= self.min:
            return None
        if x > self.max:
            return self.max
        if self.bits == 1:
            return 0 if (x == 1 and self.min == 0) else None
        h, l = self._high(x), self._low(x)
        c = self.clusters.get(h)
        if c is not None and c.min is not None and l > c.min:
            return self._index(h, c.predecessor(l))
        if self.summary is None:
            return self.min if x > self.min else None
        pred_cluster = self.summary.predecessor(h)
        if pred_cluster is None:
            return self.min if x > self.min else None
        return self._index(pred_cluster, self.clusters[pred_cluster].max)

    def delete(self, x: int) -> bool:
        self._check(x)
        if not self.member(x):
            return False
        self._delete_present(x)
        self._size -= 1
        return True

    def _delete_present(self, x: int) -> None:
        if self.min == self.max:
            self.min = self.max = None
            return
        if self.bits == 1:
            if x == 0:
                self.min = 1
            else:
                self.max = 0
            return
        if x == self.min:
            first_c = self.summary.min
            x = self._index(first_c, self.clusters[first_c].min)
            self.min = x
        h, l = self._high(x), self._low(x)
        c = self.clusters[h]
        c._delete_present(l)
        c._size -= 1
        if c.min is None:
            del self.clusters[h]
            self.summary._delete_present(h)
            self.summary._size -= 1
            if self.summary.min is None:
                self.summary = None
        if x == self.max:
            if self.summary is None or self.summary.max is None:
                self.max = self.min
            else:
                last_c = self.summary.max
                self.max = self._index(last_c, self.clusters[last_c].max)

    def pop_min(self) -> Optional[int]:
        if self.min is None:
            return None
        val = self.min
        self.delete(val)
        return val

    def pop_max(self) -> Optional[int]:
        if self.max is None:
            return None
        val = self.max
        self.delete(val)
        return val
