#!/usr/bin/env python3
"""CHD Minimal Perfect Hash Function (MPHF) Engine (V3).

Implements Belazzougui-Botelho-Dietzfelbinger (2009) Compress-Hash-Displace (CHD)
for bijective O(1) mapping of N static keys -> {0, 1, ..., N-1} with zero collisions.
Note: Pure CHD MPHF (queries on non-member keys return an arbitrary slot in [0, N-1];
pair with a separate key/fingerprint table if membership testing is required).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time


def _h64(key: bytes, seed: int) -> int:
    d = hashlib.blake2b(key, digest_size=8, person=seed.to_bytes(8, "little", signed=False)).digest()
    return int.from_bytes(d, "little")


class CHDMphf:
    """Minimal Perfect Hash Function using Compress-Hash-Displace (CHD)."""

    def __init__(self, keys: list[str], lambda_bucket: float = 4.0, d_max: int = 50000, max_restarts: int = 8):
        uniq = list(dict.fromkeys(keys))
        self.n = len(uniq)
        self.seed0 = 0x9E3779B97F4A7C15
        if self.n == 0:
            self.r = 0
            self.displacements: list[int] = []
            return
        self.r = max(1, int(math.ceil(self.n / lambda_bucket)))
        encoded = [k.encode("utf-8") for k in uniq]

        for attempt in range(max_restarts):
            self.seed0 = (0x9E3779B97F4A7C15 + attempt * 0xBF58476D1CE4E5B9) & ((1 << 64) - 1)
            buckets: list[list[bytes]] = [[] for _ in range(self.r)]
            for kb in encoded:
                buckets[_h64(kb, self.seed0) % self.r].append(kb)

            order = sorted(range(self.r), key=lambda b: len(buckets[b]), reverse=True)
            occupied = bytearray(self.n)
            self.displacements = [0] * self.r
            failed = False

            for b in order:
                bkeys = buckets[b]
                if not bkeys:
                    self.displacements[b] = 0
                    continue
                d = 1
                placed = False
                while d <= d_max:
                    slots = []
                    seen_local = set()
                    ok = True
                    for kb in bkeys:
                        s = _h64(kb, d) % self.n
                        if occupied[s] or s in seen_local:
                            ok = False
                            break
                        seen_local.add(s)
                        slots.append(s)
                    if ok:
                        for s in slots:
                            occupied[s] = 1
                        self.displacements[b] = d
                        placed = True
                        break
                    d += 1
                if not placed:
                    failed = True
                    break
            if not failed:
                return
        raise RuntimeError(f"CHD construction failed after {max_restarts} seed restarts (d_max={d_max})")

    def lookup(self, key: str) -> int:
        if self.n == 0:
            raise KeyError("Cannot lookup in an empty CHDMphf")
        kb = key.encode("utf-8")
        b = _h64(kb, self.seed0) % self.r
        d = self.displacements[b]
        return _h64(kb, d) % self.n

    def bits_per_key_metrics(self) -> dict[str, float]:
        if self.n == 0:
            return {"elias_gamma_bits_per_key": 0.0, "total_with_header_bits_per_key": 0.0}
        # Encode (d + 1) >= 1 for valid Elias-Gamma codewords
        eg_bits = sum(2 * (d + 1).bit_length() - 1 for d in self.displacements)
        # Add 192-bit header (n, r, seed0) + 16-bit block index per 32 buckets for O(1) random access
        overhead_bits = 192 + (self.r // 32 + 1) * 16
        return {
            "elias_gamma_bits_per_key": round(eg_bits / self.n, 3),
            "total_with_header_bits_per_key": round((eg_bits + overhead_bits) / self.n, 3),
        }


def self_test() -> int:
    # 1) Empty keyset safety check
    empty = CHDMphf([])
    try:
        empty.lookup("a")
        raise AssertionError("Expected KeyError on empty CHDMphf.lookup()")
    except KeyError:
        pass

    # 2) N=2000 bijection & throughput check
    keys = [f"key_{i:06d}_asset" for i in range(2000)]
    t0 = time.perf_counter()
    mphf = CHDMphf(keys, lambda_bucket=4.0)
    build_ms = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    slots = [mphf.lookup(k) for k in keys]
    lookup_ms = (time.perf_counter() - t1) * 1000.0
    assert len(set(slots)) == len(keys) and min(slots) == 0 and max(slots) == len(keys) - 1
    metrics = mphf.bits_per_key_metrics()
    assert metrics["elias_gamma_bits_per_key"] < 4.5
    print(json.dumps({
        "status": "PASS",
        "keys": len(keys),
        "buckets": mphf.r,
        "max_displacement": max(mphf.displacements),
        **metrics,
        "build_ms": round(build_ms, 2),
        "lookup_2000_ms": round(lookup_ms, 2),
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="CHD Minimal Perfect Hash Function engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
