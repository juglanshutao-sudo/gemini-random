"""Pure-Python Probabilistic Set Membership Filters (V2): Bloom, Counting Bloom, Cuckoo (8b/12b), Static Xor8."""
from __future__ import annotations
import hashlib
import math
import struct
from typing import Iterable, List, Tuple


def _splitmix64(x: int) -> int:
    z = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


def _hash64(key: bytes, seed: int = 0) -> int:
    h = hashlib.blake2b(key, digest_size=8, person=struct.pack("<Q", seed & 0xFFFFFFFFFFFFFFFF))
    return struct.unpack("<Q", h.digest())[0]


def _hash_pair(key: bytes) -> Tuple[int, int]:
    h = hashlib.blake2b(key, digest_size=16).digest()
    return struct.unpack("<QQ", h)


class StandardBloomFilter:
    def __init__(self, expected_n: int, target_fpr: float = 1.0 / 256.0):
        self.expected_n = max(1, expected_n)
        self.target_fpr = target_fpr
        m = int(math.ceil(-self.expected_n * math.log(target_fpr) / (math.log(2) ** 2)))
        self.m = max(64, m)
        self.k = max(1, int(round((self.m / self.expected_n) * math.log(2))))
        self.bits = bytearray((self.m + 7) // 8)
        self.count = 0

    def add(self, key: bytes) -> None:
        h1, h2 = _hash_pair(key)
        h2 |= 1
        for i in range(self.k):
            idx = (h1 + i * h2) % self.m
            self.bits[idx >> 3] |= 1 << (idx & 7)
        self.count += 1

    def contains(self, key: bytes) -> bool:
        h1, h2 = _hash_pair(key)
        h2 |= 1
        for i in range(self.k):
            idx = (h1 + i * h2) % self.m
            if not (self.bits[idx >> 3] & (1 << (idx & 7))):
                return False
        return True

    def theoretical_fpr(self) -> float:
        return (1.0 - math.exp(-self.k * self.count / self.m)) ** self.k

    def memory_bits(self) -> int:
        return len(self.bits) * 8


class CountingBloomFilter:
    """4-bit nibble-packed Counting Bloom Filter with sticky saturation at 15."""
    def __init__(self, expected_n: int, target_fpr: float = 1.0 / 256.0):
        self.expected_n = max(1, expected_n)
        self.target_fpr = target_fpr
        m = int(math.ceil(-self.expected_n * math.log(target_fpr) / (math.log(2) ** 2)))
        self.m = max(64, m)
        self.k = max(1, int(round((self.m / self.expected_n) * math.log(2))))
        self.counters = bytearray((self.m + 1) // 2)
        self.count = 0

    def _get(self, idx: int) -> int:
        b = self.counters[idx >> 1]
        return (b >> 4) if (idx & 1) else (b & 0x0F)

    def _set(self, idx: int, val: int) -> None:
        val = max(0, min(15, val))
        b = self.counters[idx >> 1]
        if idx & 1:
            self.counters[idx >> 1] = (b & 0x0F) | (val << 4)
        else:
            self.counters[idx >> 1] = (b & 0xF0) | val

    def add(self, key: bytes) -> None:
        h1, h2 = _hash_pair(key)
        h2 |= 1
        for i in range(self.k):
            idx = (h1 + i * h2) % self.m
            cur = self._get(idx)
            if cur < 15:
                self._set(idx, cur + 1)
        self.count += 1

    def delete(self, key: bytes) -> bool:
        if not self.contains(key):
            return False
        h1, h2 = _hash_pair(key)
        h2 |= 1
        for i in range(self.k):
            idx = (h1 + i * h2) % self.m
            cur = self._get(idx)
            # Sticky saturation: never decrement a saturated counter (15) to avoid silent FN
            if 0 < cur < 15:
                self._set(idx, cur - 1)
        self.count = max(0, self.count - 1)
        return True

    def contains(self, key: bytes) -> bool:
        h1, h2 = _hash_pair(key)
        h2 |= 1
        for i in range(self.k):
            idx = (h1 + i * h2) % self.m
            if self._get(idx) == 0:
                return False
        return True

    def theoretical_fpr(self) -> float:
        return (1.0 - math.exp(-self.k * self.count / self.m)) ** self.k

    def memory_bits(self) -> int:
        return len(self.counters) * 8


class CuckooFilter:
    """Cuckoo Filter with configurable fingerprint width (8-bit or 12-bit) and rollback-safe eviction."""
    def __init__(self, expected_n: int, fp_bits: int = 8, bucket_size: int = 4, max_kicks: int = 500, target_load: float = 0.85):
        self.fp_bits = fp_bits
        self.fp_mask = (1 << fp_bits) - 1
        self.bucket_size = bucket_size
        self.max_kicks = max_kicks
        min_buckets = max(4, int(math.ceil(expected_n / (bucket_size * target_load))))
        nb = 1
        while nb < min_buckets:
            nb <<= 1
        self.num_buckets = nb
        self.mask = nb - 1
        self.table = [0] * (self.num_buckets * self.bucket_size)
        self.count = 0
        self.kicks_total = 0

    def _fp_and_i1(self, key: bytes) -> Tuple[int, int]:
        h1, h2 = _hash_pair(key)
        fp = h2 & self.fp_mask
        if fp == 0:
            fp = 1
        return fp, h1 & self.mask

    def _alt(self, idx: int, fp: int) -> int:
        hf = ((fp * 0x5BD1E995) & 0xFFFFFFFF)
        return (idx ^ hf) & self.mask

    def _insert_bucket(self, idx: int, fp: int) -> bool:
        base = idx * self.bucket_size
        for s in range(self.bucket_size):
            if self.table[base + s] == 0:
                self.table[base + s] = fp
                return True
        return False

    def add(self, key: bytes) -> bool:
        fp, i1 = self._fp_and_i1(key)
        i2 = self._alt(i1, fp)
        if self._insert_bucket(i1, fp) or self._insert_bucket(i2, fp):
            self.count += 1
            return True
        idx = i1 if (fp & 1) else i2
        undo_log: List[Tuple[int, int]] = []
        for step in range(self.max_kicks):
            slot = (step + fp) % self.bucket_size
            pos = idx * self.bucket_size + slot
            evicted = self.table[pos]
            undo_log.append((pos, evicted))
            self.table[pos] = fp
            fp = evicted
            idx = self._alt(idx, fp)
            self.kicks_total += 1
            if self._insert_bucket(idx, fp):
                self.count += 1
                return True
        # Rollback eviction chain so no previously inserted key is silently lost
        for pos, old_fp in reversed(undo_log):
            self.table[pos] = old_fp
        return False

    def contains(self, key: bytes) -> bool:
        fp, i1 = self._fp_and_i1(key)
        for idx in (i1, self._alt(i1, fp)):
            base = idx * self.bucket_size
            for s in range(self.bucket_size):
                if self.table[base + s] == fp:
                    return True
        return False

    def delete(self, key: bytes) -> bool:
        fp, i1 = self._fp_and_i1(key)
        for idx in (i1, self._alt(i1, fp)):
            base = idx * self.bucket_size
            for s in range(self.bucket_size):
                if self.table[base + s] == fp:
                    self.table[base + s] = 0
                    self.count -= 1
                    return True
        return False

    def load_factor(self) -> float:
        return self.count / (self.num_buckets * self.bucket_size)

    def theoretical_fpr(self) -> float:
        # Occupancy-aware formula: 1 - (1 - alpha / (2^f - 1))^(2*b)
        alpha = self.load_factor()
        denom = float((1 << self.fp_bits) - 1)
        return 1.0 - (1.0 - alpha / denom) ** (2 * self.bucket_size)

    def memory_bits(self) -> int:
        return len(self.table) * self.fp_bits


class Xor8Filter:
    """Static Xor8 Filter (Graf & Lemire 2020) using independent SplitMix64 words."""
    def __init__(self, keys: Iterable[bytes], max_retries: int = 20):
        unique_keys = list(dict.fromkeys(keys))
        self.n = len(unique_keys)
        self.block_len = max(4, int(math.floor(1.23 * self.n / 3.0)) + 16)
        self.array_len = self.block_len * 3
        self.seed = 0
        self.fingerprints = bytearray(self.array_len)
        self.build_attempts = 0
        self._build(unique_keys, max_retries)

    def _hashes(self, h: int) -> Tuple[int, int, int, int]:
        # Independent SplitMix64-derived positions & fingerprint (no overlapping bit windows)
        w0 = _splitmix64(h)
        w1 = _splitmix64(w0)
        w2 = _splitmix64(w1)
        w3 = _splitmix64(w2)
        h0 = (w0 & 0xFFFFFFFF) % self.block_len
        h1 = (w1 & 0xFFFFFFFF) % self.block_len + self.block_len
        h2 = (w2 & 0xFFFFFFFF) % self.block_len + 2 * self.block_len
        fp = w3 & 0xFF
        return h0, h1, h2, fp

    def _build(self, unique_keys: List[bytes], max_retries: int) -> None:
        if self.n == 0:
            return
        for attempt in range(1, max_retries + 1):
            self.build_attempts = attempt
            seed = attempt * 0x9E3779B97F4A7C15
            hashes = [_hash64(k, seed) for k in unique_keys]
            xormask = [0] * self.array_len
            counts = [0] * self.array_len
            for h in hashes:
                p0, p1, p2, _ = self._hashes(h)
                xormask[p0] ^= h; counts[p0] += 1
                xormask[p1] ^= h; counts[p1] += 1
                xormask[p2] ^= h; counts[p2] += 1

            queue = [i for i, c in enumerate(counts) if c == 1]
            stack: List[Tuple[int, int]] = []
            q_head = 0
            while q_head < len(queue):
                idx = queue[q_head]
                q_head += 1
                if counts[idx] != 1:
                    continue
                h = xormask[idx]
                stack.append((h, idx))
                p0, p1, p2, _ = self._hashes(h)
                for p in (p0, p1, p2):
                    xormask[p] ^= h
                    counts[p] -= 1
                    if counts[p] == 1:
                        queue.append(p)

            if len(stack) == self.n:
                self.seed = seed
                fp_arr = bytearray(self.array_len)
                for h, idx in reversed(stack):
                    p0, p1, p2, fp = self._hashes(h)
                    fp_arr[idx] = fp ^ fp_arr[p0] ^ fp_arr[p1] ^ fp_arr[p2]
                self.fingerprints = fp_arr
                return
        raise RuntimeError(f"Xor8 peeling failed after {max_retries} seeds for n={self.n}")

    def contains(self, key: bytes) -> bool:
        if self.n == 0:
            return False
        h = _hash64(key, self.seed)
        p0, p1, p2, fp = self._hashes(h)
        return (self.fingerprints[p0] ^ self.fingerprints[p1] ^ self.fingerprints[p2]) == fp

    def theoretical_fpr(self) -> float:
        return 1.0 / 256.0

    def memory_bits(self) -> int:
        return len(self.fingerprints) * 8
