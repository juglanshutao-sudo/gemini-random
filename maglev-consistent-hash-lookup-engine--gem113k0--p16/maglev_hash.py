#!/usr/bin/env python3
"""
P16: Maglev (Eisenbud et al., Google NSDI 2016) Consistent Hashing Lookup Table Engine
Batch: 20270102-gem-113k0 (gem113k0)
"""
import hashlib
import math
import statistics
import time


class MaglevRouter:
    """Google Maglev O(1) lookup table consistent hashing with near-uniform balance & minimal disruption."""

    def __init__(self, backends: list[str], table_size: int = 65537):
        if table_size < 3 or not self._is_prime(table_size):
            raise ValueError(f"table_size must be a prime >= 3, got {table_size}")
        self.M = table_size
        self.backends = sorted(set(backends))
        self.lookup: list[str] = []
        if self.backends:
            self._populate()

    @staticmethod
    def _is_prime(n: int) -> bool:
        if n < 2:
            return False
        if n % 2 == 0:
            return n == 2
        d = 3
        while d * d <= n:
            if n % d == 0:
                return False
            d += 2
        return True

    def _hash_pair(self, name: str) -> tuple[int, int]:
        h1 = int.from_bytes(hashlib.blake2b(f"off:{name}".encode(), digest_size=8).digest(), "little")
        h2 = int.from_bytes(hashlib.blake2b(f"skip:{name}".encode(), digest_size=8).digest(), "little")
        offset = h1 % self.M
        skip = (h2 % (self.M - 1)) + 1
        return offset, skip

    def _populate(self):
        n = len(self.backends)
        M = self.M
        offsets = []
        skips = []
        for b in self.backends:
            o, s = self._hash_pair(b)
            offsets.append(o)
            skips.append(s)
        nxt = [0] * n
        entry = [-1] * M
        filled = 0
        while filled < M:
            for i in range(n):
                c = (offsets[i] + nxt[i] * skips[i]) % M
                while entry[c] >= 0:
                    nxt[i] += 1
                    c = (offsets[i] + nxt[i] * skips[i]) % M
                entry[c] = i
                nxt[i] += 1
                filled += 1
                if filled == M:
                    break
        self.lookup = [self.backends[idx] for idx in entry]

    def route(self, key: str) -> str:
        if not self.lookup:
            raise LookupError("No backends registered in MaglevRouter")
        h = int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "little")
        return self.lookup[h % self.M]


def self_test():
    backends = [f"node-{i:02d}" for i in range(10)]
    t0 = time.perf_counter()
    r1 = MaglevRouter(backends, table_size=65537)
    build_ms = (time.perf_counter() - t0) * 1000.0

    # 1. Table balance check (every backend gets floor(M/N) or ceil(M/N) slots!)
    counts = {b: 0 for b in backends}
    for b in r1.lookup:
        counts[b] += 1
    assert max(counts.values()) - min(counts.values()) <= 1, f"Imbalanced lookup table: {counts}"

    # 2. Minimal disruption on removing 1 of 10 backends (~10% ideal)
    r2 = MaglevRouter(backends[:-1], table_size=65537)
    keys = [f"req-key-{i}" for i in range(10000)]
    t1 = time.perf_counter()
    m1 = [r1.route(k) for k in keys]
    route_ms = (time.perf_counter() - t1) * 1000.0
    m2 = [r2.route(k) for k in keys]
    moved = sum(1 for a, b in zip(m1, m2) if a != b)
    move_pct = moved / len(keys) * 100.0
    assert move_pct < 15.0, f"Disruption too high: {move_pct:.2f}%"

    # 3. Load balance CV across 10k routed keys
    kcnt = {b: 0 for b in backends}
    for b in m1:
        kcnt[b] += 1
    cv = statistics.stdev(kcnt.values()) / statistics.mean(kcnt.values())
    assert cv < 0.08, f"Key routing CV too high: {cv:.4f}"

    print(f"MAGLEV SELF-TEST PASS: table_M=65537, build_ms={build_ms:.2f}, route_10k_ms={route_ms:.2f}, "
          f"slot_spread={max(counts.values())-min(counts.values())}, remove_1of10_moved={move_pct:.2f}%, cv={cv:.4f}")

if __name__ == "__main__":
    self_test()
