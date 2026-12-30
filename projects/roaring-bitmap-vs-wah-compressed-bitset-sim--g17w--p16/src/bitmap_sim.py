"""Roaring Bitmap (Array/Bitset/Run Containers) vs WAH Compressed Bitset Simulator."""
from __future__ import annotations

import argparse
import json
from bisect import bisect_left
from typing import Dict, Iterable, List, Set, Tuple

ARRAY_MAX_CARD = 4096


class RoaringContainer:
    """16-bit container supporting Array, Bitset (8KB), and Run (RLE) representations."""

    def __init__(self, kind: str = "array", data=None) -> None:
        self.kind = kind  # "array" | "bitset" | "run"
        if kind == "array":
            self.data: List[int] = sorted(set(data or []))
        elif kind == "bitset":
            self.data: bytearray = bytearray(data) if data is not None else bytearray(8192)
        elif kind == "run":
            self.data: List[Tuple[int, int]] = list(data or [])  # (start, length_minus_1)
        else:
            raise ValueError(f"Unknown container kind: {kind}")

    def to_set(self) -> Set[int]:
        if self.kind == "array":
            return set(self.data)
        if self.kind == "run":
            out: Set[int] = set()
            for start, length_m1 in self.data:
                out.update(range(start, start + length_m1 + 1))
            return out
        out = set()
        for byte_idx, b in enumerate(self.data):
            if b:
                base = byte_idx << 3
                for bit in range(8):
                    if (b >> bit) & 1:
                        out.add(base | bit)
        return out

    @classmethod
    def from_sorted(cls, vals: List[int], optimize_runs: bool = False) -> "RoaringContainer":
        if not vals:
            return cls("array", [])
        if optimize_runs:
            runs: List[Tuple[int, int]] = []
            start = vals[0]
            prev = vals[0]
            for v in vals[1:]:
                if v == prev + 1:
                    prev = v
                else:
                    runs.append((start, prev - start))
                    start = prev = v
            runs.append((start, prev - start))
            run_bytes = 2 + 4 * len(runs)
            arr_bytes = 2 * len(vals)
            if run_bytes < min(arr_bytes, 8192):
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
    """32-bit unsigned integer Roaring Bitmap with Array, Bitset, and Run containers."""

    def __init__(self, values: Iterable[int] = (), optimize_runs: bool = False) -> None:
        buckets: Dict[int, Set[int]] = {}
        for v in values:
            if v < 0 or v >= (1 << 32):
                raise ValueError("RoaringBitmap values must be uint32")
            hi, lo = v >> 16, v & 0xFFFF
            buckets.setdefault(hi, set()).add(lo)
        self.containers: Dict[int, RoaringContainer] = {
            hi: RoaringContainer.from_sorted(sorted(los), optimize_runs=optimize_runs)
            for hi, los in sorted(buckets.items())
        }

    def to_set(self) -> Set[int]:
        out: Set[int] = set()
        for hi, cont in self.containers.items():
            prefix = hi << 16
            for lo in cont.to_set():
                out.add(prefix | lo)
        return out

    def union(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi in sorted(set(self.containers) | set(other.containers)):
            a = self.containers[hi].to_set() if hi in self.containers else set()
            b = other.containers[hi].to_set() if hi in other.containers else set()
            u = sorted(a | b)
            if u:
                res.containers[hi] = RoaringContainer.from_sorted(u, optimize_runs=optimize_runs)
        return res

    def intersection(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi in sorted(set(self.containers) & set(other.containers)):
            inter = sorted(self.containers[hi].to_set() & other.containers[hi].to_set())
            if inter:
                res.containers[hi] = RoaringContainer.from_sorted(inter, optimize_runs=optimize_runs)
        return res

    def difference(self, other: "RoaringBitmap", optimize_runs: bool = False) -> "RoaringBitmap":
        res = RoaringBitmap()
        for hi, cont in self.containers.items():
            a = cont.to_set()
            b = other.containers[hi].to_set() if hi in other.containers else set()
            diff = sorted(a - b)
            if diff:
                res.containers[hi] = RoaringContainer.from_sorted(diff, optimize_runs=optimize_runs)
        return res

    def byte_size(self) -> int:
        # 8-byte header + 4 bytes per container metadata + container payload
        return 8 + 4 * len(self.containers) + sum(c.byte_size() for c in self.containers.values())

    def container_summary(self) -> Dict[str, int]:
        counts = {"array": 0, "bitset": 0, "run": 0}
        for c in self.containers.values():
            counts[c.kind] += 1
        return counts


class WAHBitmap:
    """31-bit Word-Aligned Hybrid (WAH) RLE-compressed bitmap."""

    FILL_BIT = 1 << 31
    FILL_ONE = 1 << 30
    COUNT_MASK = (1 << 30) - 1
    LITERAL_MASK = (1 << 31) - 1

    def __init__(self, words: List[int] | None = None) -> None:
        self.words: List[int] = list(words or [])

    @classmethod
    def from_values(cls, values: Iterable[int]) -> "WAHBitmap":
        vals = sorted(set(values))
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
                words.append(cls.FILL_BIT | zero_run)
                cur_w = next_w
            lit = 0
            while idx < n and vals[idx] // 31 == cur_w:
                lit |= 1 << (vals[idx] % 31)
                idx += 1
            if lit == cls.LITERAL_MASK:
                if words and (words[-1] & cls.FILL_BIT) and (words[-1] & cls.FILL_ONE):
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

    def byte_size(self) -> int:
        return 4 * len(self.words)


def main() -> None:
    ap = argparse.ArgumentParser(description="Roaring vs WAH Compression Benchmark")
    ap.add_argument("--size", type=int, default=10000)
    args = ap.parse_args()
    clustered = list(range(0, args.size))
    sparse = [i * 97 for i in range(args.size // 4)]
    r_c = RoaringBitmap(clustered, optimize_runs=True)
    w_c = WAHBitmap.from_values(clustered)
    r_s = RoaringBitmap(sparse, optimize_runs=True)
    w_s = WAHBitmap.from_values(sparse)
    print(
        json.dumps(
            {
                "clustered": {"roaring_bytes": r_c.byte_size(), "wah_bytes": w_c.byte_size(), "containers": r_c.container_summary()},
                "sparse": {"roaring_bytes": r_s.byte_size(), "wah_bytes": w_s.byte_size(), "containers": r_s.container_summary()},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
