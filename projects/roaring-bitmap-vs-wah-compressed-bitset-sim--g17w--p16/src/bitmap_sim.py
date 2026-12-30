"""Roaring Bitmap (Native Container Kernels) vs WAH Compressed Bitset Simulator (V2)."""
from __future__ import annotations

from typing import Dict, Iterable, List, Set, Tuple

ARRAY_MAX_CARD = 4096


def _array_union(a: List[int], b: List[int]) -> List[int]:
    i = j = 0
    out: List[int] = []
    na, nb = len(a), len(b)
    while i < na and j < nb:
        if a[i] < b[j]:
            out.append(a[i]); i += 1
        elif b[j] < a[i]:
            out.append(b[j]); j += 1
        else:
            out.append(a[i]); i += 1; j += 1
    if i < na:
        out.extend(a[i:])
    if j < nb:
        out.extend(b[j:])
    return out


def _array_inter(a: List[int], b: List[int]) -> List[int]:
    i = j = 0
    out: List[int] = []
    na, nb = len(a), len(b)
    while i < na and j < nb:
        if a[i] < b[j]:
            i += 1
        elif b[j] < a[i]:
            j += 1
        else:
            out.append(a[i]); i += 1; j += 1
    return out


def _array_diff(a: List[int], b: List[int]) -> List[int]:
    i = j = 0
    out: List[int] = []
    na, nb = len(a), len(b)
    while i < na and j < nb:
        if a[i] < b[j]:
            out.append(a[i]); i += 1
        elif b[j] < a[i]:
            j += 1
        else:
            i += 1; j += 1
    if i < na:
        out.extend(a[i:])
    return out


class RoaringContainer:
    def __init__(self, kind: str = "array", data=None) -> None:
        self.kind = kind
        if kind == "array":
            self.data: List[int] = sorted(set(data or []))
        elif kind == "bitset":
            self.data: bytearray = bytearray(data) if data is not None else bytearray(8192)
        elif kind == "run":
            self.data: List[Tuple[int, int]] = list(data or [])
        else:
            raise ValueError(f"Unknown container kind: {kind}")

    def to_sorted(self) -> List[int]:
        if self.kind == "array":
            return list(self.data)
        if self.kind == "run":
            out: List[int] = []
            for start, lm1 in self.data:
                out.extend(range(start, start + lm1 + 1))
            return out
        out = []
        for bi, b in enumerate(self.data):
            if b:
                base = bi << 3
                for bit in range(8):
                    if (b >> bit) & 1:
                        out.append(base | bit)
        return out

    def to_set(self) -> Set[int]:
        return set(self.to_sorted())

    def to_bitset(self) -> bytearray:
        if self.kind == "bitset":
            return bytearray(self.data)
        bs = bytearray(8192)
        for v in self.to_sorted():
            bs[v >> 3] |= 1 << (v & 7)
        return bs

    @classmethod
    def from_bitset(cls, bs: bytearray, optimize_runs: bool = False) -> "RoaringContainer":
        card = sum(b.bit_count() for b in bs)
        if card == 0:
            return cls("array", [])
        if card <= ARRAY_MAX_CARD or optimize_runs:
            vals = cls("bitset", bs).to_sorted()
            return cls.from_sorted(vals, optimize_runs=optimize_runs)
        return cls("bitset", bs)

    @classmethod
    def from_sorted(cls, vals: List[int], optimize_runs: bool = False) -> "RoaringContainer":
        if not vals:
            return cls("array", [])
        if optimize_runs:
            runs: List[Tuple[int, int]] = []
            start = prev = vals[0]
            for v in vals[1:]:
                if v == prev + 1:
                    prev = v
                else:
                    runs.append((start, prev - start))
                    start = prev = v
            runs.append((start, prev - start))
            if (2 + 4 * len(runs)) < min(2 * len(vals), 8192):
                return cls("run", runs)
        if len(vals) <= ARRAY_MAX_CARD:
            return cls("array", vals)
        bs = bytearray(8192)
        for v in vals:
            bs[v >> 3] |= 1 << (v & 7)
        return cls("bitset", bs)

    def byte_size(self) -> int:
        if self.kind == "array":
            return 2 * len(self.data)
        if self.kind == "bitset":
            return 8192
        return 2 + 4 * len(self.data)


class RoaringBitmap:
    def __init__(self, values: Iterable[int] = (), optimize_runs: bool = False) -> None:
        buckets: Dict[int, Set[int]] = {}
        for v in values:
            if not (0 <= v < (1 << 32)):
                raise ValueError("RoaringBitmap values must be uint32")
            buckets.setdefault(v >> 16, set()).add(v & 0xFFFF)
        self.containers: Dict[int, RoaringContainer] = {
            hi: RoaringContainer.from_sorted(sorted(los), optimize_runs=optimize_runs)
            for hi, los in sorted(buckets.items())
        }

    def to_set(self) -> Set[int]:
        out: Set[int] = set()
        for hi, cont in self.containers.items():
            prefix = hi << 16
            for lo in cont.to_sorted():
                out.add(prefix | lo)
        return out

    def union(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi in sorted(set(self.containers) | set(other.containers)):
            ca, cb = self.containers.get(hi), other.containers.get(hi)
            if ca is None:
                res.containers[hi] = RoaringContainer.from_sorted(cb.to_sorted(), optimize_runs=optimize_runs)
            elif cb is None:
                res.containers[hi] = RoaringContainer.from_sorted(ca.to_sorted(), optimize_runs=optimize_runs)
            elif ca.kind == "array" and cb.kind == "array":
                res.containers[hi] = RoaringContainer.from_sorted(_array_union(ca.data, cb.data), optimize_runs=optimize_runs)
            elif ca.kind == "bitset" and cb.kind == "bitset":
                bs = bytearray(a | b for a, b in zip(ca.data, cb.data))
                res.containers[hi] = RoaringContainer.from_bitset(bs, optimize_runs=optimize_runs)
            else:
                res.containers[hi] = RoaringContainer.from_sorted(_array_union(ca.to_sorted(), cb.to_sorted()), optimize_runs=optimize_runs)
        return res

    def intersection(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi in sorted(set(self.containers) & set(other.containers)):
            ca, cb = self.containers[hi], other.containers[hi]
            if ca.kind == "array" and cb.kind == "array":
                inter = _array_inter(ca.data, cb.data)
                if inter:
                    res.containers[hi] = RoaringContainer.from_sorted(inter, optimize_runs=optimize_runs)
            elif ca.kind == "bitset" and cb.kind == "bitset":
                bs = bytearray(a & b for a, b in zip(ca.data, cb.data))
                cont = RoaringContainer.from_bitset(bs, optimize_runs=optimize_runs)
                if cont.to_sorted():
                    res.containers[hi] = cont
            else:
                inter = _array_inter(ca.to_sorted(), cb.to_sorted())
                if inter:
                    res.containers[hi] = RoaringContainer.from_sorted(inter, optimize_runs=optimize_runs)
        return res

    def difference(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi, ca in self.containers.items():
            cb = other.containers.get(hi)
            if cb is None:
                res.containers[hi] = RoaringContainer.from_sorted(ca.to_sorted(), optimize_runs=optimize_runs)
            elif ca.kind == "array" and cb.kind == "array":
                diff = _array_diff(ca.data, cb.data)
                if diff:
                    res.containers[hi] = RoaringContainer.from_sorted(diff, optimize_runs=optimize_runs)
            elif ca.kind == "bitset" and cb.kind == "bitset":
                bs = bytearray(a & (~b & 0xFF) for a, b in zip(ca.data, cb.data))
                cont = RoaringContainer.from_bitset(bs, optimize_runs=optimize_runs)
                if cont.to_sorted():
                    res.containers[hi] = cont
            else:
                diff = _array_diff(ca.to_sorted(), cb.to_sorted())
                if diff:
                    res.containers[hi] = RoaringContainer.from_sorted(diff, optimize_runs=optimize_runs)
        return res

    def byte_size(self) -> int:
        return 8 + 4 * len(self.containers) + sum(c.byte_size() for c in self.containers.values())

    def container_summary(self) -> Dict[str, int]:
        counts = {"array": 0, "bitset": 0, "run": 0}
        for c in self.containers.values():
            counts[c.kind] += 1
        return counts


class WAHBitmap:
    FILL_BIT = 1 << 31
    FILL_ONE = 1 << 30
    COUNT_MASK = (1 << 30) - 1
    LITERAL_MASK = (1 << 31) - 1

    def __init__(self, words: List[int] | None = None) -> None:
        self.words: List[int] = list(words or [])

    @classmethod
    def from_values(cls, values: Iterable[int]) -> "WAHBitmap":
        vals_raw = list(values)
        for v in vals_raw:
            if not (0 <= v < (1 << 32)):
                raise ValueError("WAHBitmap values must be uint32")
        vals = sorted(set(vals_raw))
        if not vals:
            return cls([])
        words: List[int] = []
        max_word = vals[-1] // 31
        idx = 0
        n = len(vals)
        cur_w = 0
        while cur_w <= max_word:
            next_w = vals[idx] // 31
            if next_w > cur_w:
                zero_run = next_w - cur_w
                while zero_run > 0:
                    chunk = min(zero_run, cls.COUNT_MASK)
                    words.append(cls.FILL_BIT | chunk)
                    zero_run -= chunk
                cur_w = next_w
            lit = 0
            while idx < n and vals[idx] // 31 == cur_w:
                lit |= 1 << (vals[idx] % 31)
                idx += 1
            if lit == cls.LITERAL_MASK:
                if words and (words[-1] & cls.FILL_BIT) and (words[-1] & cls.FILL_ONE) and (words[-1] & cls.COUNT_MASK) < cls.COUNT_MASK:
                    words[-1] += 1
                else:
                    words.append(cls.FILL_BIT | cls.FILL_ONE | 1)
            else:
                words.append(lit)
            cur_w += 1
        return cls(words)

    def to_set(self) -> Set[int]:
        out: Set[int] = set()
        bit_pos = 0
        for w in self.words:
            if w & self.FILL_BIT:
                count = w & self.COUNT_MASK
                if w & self.FILL_ONE:
                    out.update(range(bit_pos, bit_pos + 31 * count))
                bit_pos += 31 * count
            else:
                for b in range(31):
                    if (w >> b) & 1:
                        out.add(bit_pos + b)
                bit_pos += 31
        return out

    def union(self, other: "WAHBitmap") -> "WAHBitmap":
        return WAHBitmap.from_values(self.to_set() | other.to_set())

    def intersection(self, other: "WAHBitmap") -> "WAHBitmap":
        return WAHBitmap.from_values(self.to_set() & other.to_set())

    def difference(self, other: "WAHBitmap") -> "WAHBitmap":
        return WAHBitmap.from_values(self.to_set() - other.to_set())

    def byte_size(self) -> int:
        return 4 * len(self.words)
