#!/usr/bin/env python3
"""
P16: Binary Fuse Filter (Graf & Lemire, 2022, ACM JEA) 3-Wise Static Membership Engine
Batch: 20270102-gem-103a9 (gem103a9)
"""
import math
import random
import time


def _mix64(k: int) -> int:
    k &= 0xFFFFFFFFFFFFFFFF
    k ^= k >> 30
    k = (k * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    k ^= k >> 27
    k = (k * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    k ^= k >> 31
    return k


class BinaryFuseFilter:
    """3-wise Binary Fuse Filter with b-bit fingerprints (default 8-bit, FPR ~ 1/256 = 0.39%)."""

    def __init__(self, keys, bits: int = 8, max_retries: int = 16):
        if bits not in (8, 16):
            raise ValueError("bits must be 8 or 16")
        uniq = list(dict.fromkeys(keys))
        for k in uniq:
            if not isinstance(k, int) or isinstance(k, bool) or k < 0 or k > 0xFFFFFFFFFFFFFFFF:
                raise ValueError(f"Key {k!r} out of unsigned 64-bit integer range [0, 2^64 - 1]")
        self.n = len(uniq)
        self.bits = bits
        self.mask = (1 << bits) - 1
        if self.n == 0:
            self.seg_len = 1
            self.seg_count_len = 1
            self.capacity = 3
            self.seed = 0
            self.fingerprints = [0, 0, 0]
            return

        # Segment length power of 2 following Graf & Lemire (2022)
        arity = 3
        seg_exp = max(2, int(round(math.log(max(self.n, 16), 3.33) + 2.25)))
        self.seg_len = 1 << min(seg_exp, 18)
        size_factor = max(1.125, 0.875 + 0.25 * max(1.0, math.log(1000000.0) / math.log(max(self.n, 100))))
        cap = int(math.ceil(self.n * size_factor))
        seg_count = max(arity, (cap + self.seg_len - 1) // self.seg_len)
        self.seg_count_len = seg_count - 2
        self.capacity = seg_count * self.seg_len

        for attempt in range(max_retries):
            seed = _mix64(0x9E3779B97F4A7C15 + attempt * 0x100000001B3)
            ok, fps = self._build(uniq, seed)
            if ok:
                self.seed = seed
                self.fingerprints = fps
                return
        raise RuntimeError("BinaryFuseFilter failed to peel within max_retries")

    def _hashes(self, key: int, seed: int):
        h = _mix64(key ^ seed)
        # Map top bits to segment start in [0, seg_count_len - 1]
        seg = ((h >> 32) * self.seg_count_len) >> 32
        h0 = seg * self.seg_len + (h & (self.seg_len - 1))
        h1 = (seg + 1) * self.seg_len + ((h >> 16) & (self.seg_len - 1))
        h2 = (seg + 2) * self.seg_len + (((h >> 32) ^ (h >> 48)) & (self.seg_len - 1))
        fp = (h ^ (h >> 32)) & self.mask
        return h0, h1, h2, fp

    def _build(self, keys, seed: int):
        cap = self.capacity
        t2count = [0] * cap
        t2hash = [0] * cap
        for k in keys:
            h0, h1, h2, _ = self._hashes(k, seed)
            t2count[h0] += 1; t2hash[h0] ^= k
            t2count[h1] += 1; t2hash[h1] ^= k
            t2count[h2] += 1; t2hash[h2] ^= k

        alone = [i for i in range(cap) if t2count[i] == 1]
        stack = []
        while alone:
            idx = alone.pop()
            if t2count[idx] != 1:
                continue
            k = t2hash[idx]
            stack.append((k, idx))
            h0, h1, h2, _ = self._hashes(k, seed)
            for h in (h0, h1, h2):
                t2count[h] -= 1
                t2hash[h] ^= k
                if t2count[h] == 1:
                    alone.append(h)

        if len(stack) != len(keys):
            return False, None

        fps = [0] * cap
        for k, idx in reversed(stack):
            h0, h1, h2, fp = self._hashes(k, seed)
            fps[idx] = (fp ^ fps[h0] ^ fps[h1] ^ fps[h2]) & self.mask
        return True, fps

    def contains(self, key: int) -> bool:
        if self.n == 0:
            return False
        h0, h1, h2, fp = self._hashes(key, self.seed)
        return ((self.fingerprints[h0] ^ self.fingerprints[h1] ^ self.fingerprints[h2]) & self.mask) == fp

    def bits_per_key(self) -> float:
        return (self.capacity * self.bits) / max(1, self.n)


def self_test():
    rng = random.Random(103)
    keys = rng.sample(range(1, 10_000_000), 5000)
    t0 = time.perf_counter()
    bf8 = BinaryFuseFilter(keys, bits=8)
    build_ms = (time.perf_counter() - t0) * 1000.0
    # 0% false negatives
    for k in keys:
        assert bf8.contains(k), f"False negative on key {k}"
    # Empirical FPR on 20,000 disjoint probes
    key_set = set(keys)
    probes = [x for x in range(20_000_000, 20_020_000) if x not in key_set]
    t1 = time.perf_counter()
    fp_cnt = sum(1 for x in probes if bf8.contains(x))
    q_ms = (time.perf_counter() - t1) * 1000.0
    fpr = fp_cnt / len(probes)
    assert fpr < 0.01, f"Unexpectedly high 8-bit FPR: {fpr}"
    bf16 = BinaryFuseFilter(keys, bits=16)
    for k in keys:
        assert bf16.contains(k)
    fp16 = sum(1 for x in probes if bf16.contains(x)) / len(probes)
    assert fp16 < 0.001, f"Unexpectedly high 16-bit FPR: {fp16}"
    print(f"BINARY FUSE SELF-TEST PASS: n=5000, 8-bit bpk={bf8.bits_per_key():.2f}, FPR8={fpr:.4%}, FPR16={fp16:.4%}, build={build_ms:.2f}ms, 20k_queries={q_ms:.2f}ms")


if __name__ == "__main__":
    self_test()
