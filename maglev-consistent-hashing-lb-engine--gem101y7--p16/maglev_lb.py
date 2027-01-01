#!/usr/bin/env python3
"""
P16: Google Maglev (Eisenbud et al. NSDI 2016) Consistent Hashing Load Balancer Engine (V3)
Batch: 20270102-gem-101y7 (gem101y7)
"""
import argparse
import hashlib
import random
import struct
import sys
import time
from collections import Counter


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


class MaglevBalancer:
    def __init__(self, backends, table_size: int = 65537):
        if not _is_prime(table_size):
            raise ValueError(f"table_size must be prime, got {table_size}")
        self.M = table_size
        self.backends = []
        self.table = []
        self.rebuild(backends)

    def _offset_skip(self, name: str):
        digest = hashlib.sha256(name.encode("utf-8")).digest()
        h1, h2 = struct.unpack("<QQ", digest[:16])
        return h1 % self.M, (h2 % (self.M - 1)) + 1

    def rebuild(self, backends):
        uniq = sorted(set(backends))
        n = len(uniq)
        if n > self.M:
            raise ValueError(f"Number of unique backends ({n}) cannot exceed table_size ({self.M})")
        if n == 0:
            self.backends = []
            self.table = []
            return
        offsets, skips = [], []
        for b in uniq:
            o, s = self._offset_skip(b)
            offsets.append(o)
            skips.append(s)
        nxt = [0] * n
        entry = [-1] * self.M
        filled = 0
        while filled < self.M:
            for i in range(n):
                c = (offsets[i] + nxt[i] * skips[i]) % self.M
                while entry[c] >= 0:
                    nxt[i] += 1
                    c = (offsets[i] + nxt[i] * skips[i]) % self.M
                entry[c] = i
                nxt[i] += 1
                filled += 1
                if filled == self.M:
                    break
        new_table = [uniq[idx] for idx in entry]
        self.backends, self.table = uniq, new_table

    def lookup(self, key: str) -> str:
        if not self.table:
            raise LookupError("No backends configured")
        h = struct.unpack("<Q", hashlib.blake2b(key.encode("utf-8"), digest_size=8).digest())[0]
        return self.table[h % self.M]


def self_test() -> int:
    # Non-prime rejection test
    try:
        MaglevBalancer(["srv-00"], table_size=100)
        raise AssertionError("Non-prime table_size should raise ValueError")
    except ValueError:
        pass
    # Exceeding M rejection test
    try:
        MaglevBalancer([f"s-{i}" for i in range(10)], table_size=7)
        raise AssertionError("len(backends) > M should raise ValueError")
    except ValueError:
        pass

    backends = [f"srv-{i:02d}" for i in range(16)]
    lb = MaglevBalancer(backends, table_size=65537)
    counts = Counter(lb.table)
    ideal = 65537 / 16
    max_imbalance = max(abs(c - ideal) / ideal for c in counts.values())
    assert len(counts) == 16 and max_imbalance < 0.015

    rng = random.Random(101)
    keys = [f"flow-{rng.randrange(1_000_000_000)}" for _ in range(3000)]
    before = [lb.lookup(k) for k in keys]

    # 1-node drop churn (ideal = 1/16 = 6.25%)
    lb_drop = MaglevBalancer(backends[:-1], table_size=65537)
    after_drop = [lb_drop.lookup(k) for k in keys]
    drop_churn_pct = sum(1 for a, b in zip(before, after_drop) if a != b) / len(keys) * 100.0
    assert drop_churn_pct < 9.0, f"drop churn too high: {drop_churn_pct:.2f}%"

    # 1-node addition churn (ideal = 1/17 = 5.88%)
    lb_add = MaglevBalancer(backends + ["srv-16"], table_size=65537)
    after_add = [lb_add.lookup(k) for k in keys]
    add_churn_pct = sum(1 for a, b in zip(before, after_add) if a != b) / len(keys) * 100.0
    assert add_churn_pct < 9.0, f"add churn too high: {add_churn_pct:.2f}%"

    t0 = time.perf_counter()
    for k in keys:
        _ = lb.lookup(k)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert [lb.lookup(k) for k in keys[:50]] == before[:50]
    print(f"MAGLEV V3 SELF-TEST PASS: M=65537, backends=16, max_imbalance={max_imbalance*100:.3f}%, drop_churn={drop_churn_pct:.2f}%, add_churn={add_churn_pct:.2f}%, lookup_3k_ms={dt_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Google Maglev Consistent Hashing LB Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    ap.print_help()


if __name__ == "__main__":
    main()
