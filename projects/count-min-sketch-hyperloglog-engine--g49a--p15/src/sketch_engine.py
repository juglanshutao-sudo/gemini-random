"""Zero-dependency HyperLogLog & Count-Min Sketch streaming analytics engine (V2)."""
from __future__ import annotations
import hashlib
import math


def _hash64(item: object, seed: int = 0) -> int:
    tag = type(item).__name__
    h = hashlib.blake2b(f"{seed}:{tag}:{item}".encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "big")


class HyperLogLog:
    def __init__(self, p: int = 10):
        if not isinstance(p, int) or isinstance(p, bool) or not (4 <= p <= 16):
            raise ValueError("Precision p must be an int in [4, 16]")
        self.p = p
        self.m = 1 << p
        self.registers = [0] * self.m
        self.alpha = 0.7213 / (1.0 + 1.079 / self.m)

    def add(self, item: object) -> None:
        x = _hash64(item, 0)
        idx = x >> (64 - self.p)
        w = x & ((1 << (64 - self.p)) - 1)
        rho = (64 - self.p) - w.bit_length() + 1 if w else (64 - self.p + 1)
        if rho > self.registers[idx]:
            self.registers[idx] = rho

    def estimate(self) -> float:
        inv_sum = sum(2.0 ** (-r) for r in self.registers)
        raw = self.alpha * (self.m ** 2) / inv_sum
        zeros = self.registers.count(0)
        if raw <= 2.5 * self.m and zeros > 0:
            return self.m * math.log(self.m / zeros)
        return raw

    def merge(self, other: "HyperLogLog") -> "HyperLogLog":
        if self.p != other.p:
            raise ValueError("Cannot merge HLLs with different precision p")
        out = HyperLogLog(self.p)
        out.registers = [max(a, b) for a, b in zip(self.registers, other.registers)]
        return out


class CountMinSketch:
    def __init__(self, width: int = 256, depth: int = 4, conservative: bool = False):
        if not isinstance(width, int) or isinstance(width, bool) or width < 2:
            raise ValueError("width must be an int >= 2")
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 1:
            raise ValueError("depth must be an int >= 1")
        if not isinstance(conservative, bool):
            raise ValueError("conservative must be a bool")
        self.width = width
        self.depth = depth
        self.conservative = conservative
        self.table = [[0] * width for _ in range(depth)]

    def add(self, item: object, count: int = 1) -> None:
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError("count must be a non-negative int")
        idxs = [_hash64(item, d + 1) % self.width for d in range(self.depth)]
        if self.conservative:
            min_v = min(self.table[d][idxs[d]] for d in range(self.depth))
            target = min_v + count
            for d in range(self.depth):
                if self.table[d][idxs[d]] < target:
                    self.table[d][idxs[d]] = target
        else:
            for d in range(self.depth):
                self.table[d][idxs[d]] += count

    def query(self, item: object) -> int:
        return min(self.table[d][_hash64(item, d + 1) % self.width] for d in range(self.depth))

    def merge(self, other: "CountMinSketch") -> "CountMinSketch":
        if self.width != other.width or self.depth != other.depth:
            raise ValueError("Dimension mismatch")
        if self.conservative != other.conservative:
            raise ValueError("Cannot merge sketches with mismatched conservative update modes")
        out = CountMinSketch(self.width, self.depth, self.conservative)
        out.table = [[a + b for a, b in zip(r1, r2)] for r1, r2 in zip(self.table, other.table)]
        return out
