#!/usr/bin/env python3
"""Roaring Bitmap Set Operations Engine (Array / Bitset / Run Containers).
Implements 32-bit unsigned integer Roaring Bitmaps with 16-bit high-key chunks,
automatic Array (<=4096) <-> Bitset (>4096) conversion, RunContainer optimization,
shared container sizing, copy(), and bitwise union/intersection/difference/XOR.
"""
import argparse, json, random

ARRAY_MAX_CARD = 4096
BITSET_BYTES = 8192  # 65536 bits

def _container_bytes(kind: str, data) -> int:
    if kind == "array":
        return 2 + 2 * len(data)
    if kind == "bitset":
        return BITSET_BYTES
    return 2 + 4 * len(data)  # run container: 2B count + 4B per (start, len)

def _to_runs(sorted_vals: list[int]) -> list[tuple[int, int]]:
    if not sorted_vals:
        return []
    runs = []
    start = prev = sorted_vals[0]
    for v in sorted_vals[1:]:
        if v == prev + 1:
            prev = v
        else:
            runs.append((start, prev - start))
            start = prev = v
    runs.append((start, prev - start))
    return runs

class RoaringBitmap:
    def __init__(self, values=None):
        self.chunks: dict[int, tuple[str, object]] = {}
        if values is not None:
            for v in values:
                self.add(v)

    @staticmethod
    def _unpack_container(kind: str, data) -> set[int]:
        if kind == "array":
            return set(data)
        if kind == "bitset":
            out = set()
            for word_idx, word in enumerate(data):
                base = word_idx << 6
                w = word
                while w:
                    lsb = w & -w
                    out.add(base + lsb.bit_length() - 1)
                    w ^= lsb
            return out
        out = set()
        for start, length in data:
            out.update(range(start, start + length + 1))
        return out

    @staticmethod
    def _build_container(vals: set[int], prefer_run: bool = False) -> tuple[str, object]:
        n = len(vals)
        if n <= ARRAY_MAX_CARD:
            kind, data = "array", sorted(vals)
        else:
            words = [0] * 1024
            for v in vals:
                words[v >> 6] |= 1 << (v & 63)
            kind, data = "bitset", words
        if prefer_run:
            sv = data if kind == "array" else sorted(vals)
            runs = _to_runs(sv)
            if _container_bytes("run", runs) < _container_bytes(kind, data):
                return ("run", runs)
        return (kind, data)

    def copy(self) -> "RoaringBitmap":
        out = RoaringBitmap()
        for hi, (kind, data) in self.chunks.items():
            out.chunks[hi] = (kind, list(data))
        return out

    def add(self, x: int):
        if x < 0 or x > 0xFFFFFFFF:
            raise ValueError(f"uint32 out of range: {x}")
        hi, lo = x >> 16, x & 0xFFFF
        if hi not in self.chunks:
            self.chunks[hi] = ("array", [lo])
            return
        kind, data = self.chunks[hi]
        if kind == "array":
            import bisect
            idx = bisect.bisect_left(data, lo)
            if idx < len(data) and data[idx] == lo:
                return
            data.insert(idx, lo)
            if len(data) > ARRAY_MAX_CARD:
                self.chunks[hi] = self._build_container(set(data))
        elif kind == "bitset":
            data[lo >> 6] |= 1 << (lo & 63)
        else:
            vals = self._unpack_container(kind, data)
            vals.add(lo)
            self.chunks[hi] = self._build_container(vals, prefer_run=True)

    def __contains__(self, x: int) -> bool:
        if x < 0 or x > 0xFFFFFFFF:
            return False
        hi, lo = x >> 16, x & 0xFFFF
        if hi not in self.chunks:
            return False
        kind, data = self.chunks[hi]
        if kind == "array":
            import bisect
            idx = bisect.bisect_left(data, lo)
            return idx < len(data) and data[idx] == lo
        if kind == "bitset":
            return bool((data[lo >> 6] >> (lo & 63)) & 1)
        for start, length in data:
            if start <= lo <= start + length:
                return True
        return False

    def run_optimize(self):
        for hi, (kind, data) in list(self.chunks.items()):
            if kind == "run":
                continue
            vals = sorted(self._unpack_container(kind, data))
            runs = _to_runs(vals)
            if _container_bytes("run", runs) < _container_bytes(kind, data):
                self.chunks[hi] = ("run", runs)

    def cardinality(self) -> int:
        total = 0
        for kind, data in self.chunks.values():
            if kind == "array":
                total += len(data)
            elif kind == "bitset":
                total += sum(w.bit_count() for w in data)
            else:
                total += sum(length + 1 for _, length in data)
        return total

    def to_set(self) -> set[int]:
        out = set()
        for hi, (kind, data) in self.chunks.items():
            base = hi << 16
            for lo in self._unpack_container(kind, data):
                out.add(base | lo)
        return out

    def serialized_bytes(self) -> int:
        total = 8  # header
        for kind, data in self.chunks.values():
            total += 4 + _container_bytes(kind, data)
        return total

    def container_stats(self) -> dict[str, int]:
        st = {"array": 0, "bitset": 0, "run": 0}
        for kind, _ in self.chunks.values():
            st[kind] += 1
        return st

    def _binop(self, other: "RoaringBitmap", op: str) -> "RoaringBitmap":
        out = RoaringBitmap()
        keys = set(self.chunks) | set(other.chunks) if op in ("or", "xor") else (set(self.chunks) & set(other.chunks) if op == "and" else set(self.chunks))
        for hi in keys:
            c1 = self.chunks.get(hi)
            c2 = other.chunks.get(hi)
            prefer_run = (c1 is not None and c1[0] == "run") or (c2 is not None and c2[0] == "run")
            # Fast path for bitset-bitset operations
            if c1 and c2 and c1[0] == "bitset" and c2[0] == "bitset":
                w1, w2 = c1[1], c2[1]
                if op == "or":
                    words = [a | b for a, b in zip(w1, w2)]
                elif op == "and":
                    words = [a & b for a, b in zip(w1, w2)]
                elif op == "xor":
                    words = [a ^ b for a, b in zip(w1, w2)]
                else:
                    words = [a & ~b for a, b in zip(w1, w2)]
                card = sum(w.bit_count() for w in words)
                if card == 0:
                    continue
                if card > ARRAY_MAX_CARD:
                    out.chunks[hi] = ("bitset", words)
                else:
                    out.chunks[hi] = self._build_container(self._unpack_container("bitset", words))
                continue
            s1 = self._unpack_container(*c1) if c1 else set()
            s2 = self._unpack_container(*c2) if c2 else set()
            if op == "or":
                res = s1 | s2
            elif op == "and":
                res = s1 & s2
            elif op == "xor":
                res = s1 ^ s2
            else:
                res = s1 - s2
            if res:
                out.chunks[hi] = self._build_container(res, prefer_run=prefer_run)
        return out

    def __or__(self, other: "RoaringBitmap") -> "RoaringBitmap": return self._binop(other, "or")
    def __and__(self, other: "RoaringBitmap") -> "RoaringBitmap": return self._binop(other, "and")
    def __xor__(self, other: "RoaringBitmap") -> "RoaringBitmap": return self._binop(other, "xor")
    def __sub__(self, other: "RoaringBitmap") -> "RoaringBitmap": return self._binop(other, "sub")

def self_test():
    rng = random.Random(42)
    # Mix of contiguous run (chunk 0), dense random bitset (chunk 1), sparse array (chunk 2)
    s1 = set(range(1000, 12000)) | set(rng.sample(range(65536, 65536 + 65536), 6000)) | {131072 + 1, 131072 + 50, 131072 + 999}
    s2 = set(range(5000, 15000)) | set(rng.sample(range(65536, 65536 + 65536), 6000)) | {131072 + 50, 131072 + 200}
    r1 = RoaringBitmap(s1); r1.run_optimize()
    r2 = RoaringBitmap(s2); r2.run_optimize()
    assert r1.container_stats() == {"array": 1, "bitset": 1, "run": 1}, r1.container_stats()
    u = r1 | r2
    assert u.to_set() == (s1 | s2) and u.chunks[0][0] == "run", "Union should preserve run container"
    assert (r1 & r2).to_set() == (s1 & s2)
    assert (r1 ^ r2).to_set() == (s1 ^ s2)
    assert (r1 - r2).to_set() == (s1 - s2)
    c1 = r1.copy()
    c1.add(0xFFFFFFFF)
    assert (0xFFFFFFFF in c1) and (0xFFFFFFFF not in r1)
    bpe = round((r1.serialized_bytes() * 8) / r1.cardinality(), 3)
    print(json.dumps({"status": "PASS", "cardinality": r1.cardinality(), "containers": r1.container_stats(), "bits_per_element": bpe}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    self_test()

if __name__ == "__main__":
    main()
