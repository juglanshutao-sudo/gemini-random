"""Pure-Python Cuckoo Filter (Fan et al., CoNEXT 2014) with 4-slot buckets and deletion support."""

import hashlib
import random


class CuckooFilter:
    def __init__(self, capacity: int = 1024, bucket_size: int = 4, fp_bits: int = 12, max_kicks: int = 500, seed: int = 0):
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 4:
            raise ValueError("capacity must be int >= 4")
        if isinstance(bucket_size, bool) or not isinstance(bucket_size, int) or bucket_size < 1:
            raise ValueError("bucket_size must be int >= 1")
        if isinstance(fp_bits, bool) or not isinstance(fp_bits, int) or not (4 <= fp_bits <= 32):
            raise ValueError("fp_bits must be int in [4, 32]")
        # Power-of-two number of buckets for XOR-closed alternate index
        num_buckets = 1
        target = max(1, (capacity + bucket_size - 1) // bucket_size)
        while num_buckets < target:
            num_buckets <<= 1
        self.num_buckets = num_buckets
        self.bucket_mask = num_buckets - 1
        self.bucket_size = bucket_size
        self.fp_mask = (1 << fp_bits) - 1
        self.max_kicks = max_kicks
        self.rng = random.Random(seed)
        self.buckets: list[list[int]] = [[] for _ in range(num_buckets)]
        self.count = 0

    def _hash_item(self, item: str | bytes) -> tuple[int, int]:
        raw = item.encode("utf-8") if isinstance(item, str) else bytes(item)
        digest = hashlib.blake2b(raw, digest_size=16).digest()
        h1 = int.from_bytes(digest[:8], "little")
        fp = int.from_bytes(digest[8:], "little") & self.fp_mask
        if fp == 0:
            fp = 1  # Fingerprint must be non-zero
        return h1 & self.bucket_mask, fp

    def _alt_index(self, idx: int, fp: int) -> int:
        fp_hash = int.from_bytes(hashlib.blake2b(fp.to_bytes(4, "little"), digest_size=8).digest(), "little")
        return (idx ^ fp_hash) & self.bucket_mask

    def insert(self, item: str | bytes) -> bool:
        i1, fp = self._hash_item(item)
        i2 = self._alt_index(i1, fp)
        if len(self.buckets[i1]) < self.bucket_size:
            self.buckets[i1].append(fp)
            self.count += 1
            return True
        if len(self.buckets[i2]) < self.bucket_size:
            self.buckets[i2].append(fp)
            self.count += 1
            return True
        idx = i1 if self.rng.random() < 0.5 else i2
        cur_fp = fp
        for _ in range(self.max_kicks):
            slot = self.rng.randrange(self.bucket_size)
            cur_fp, self.buckets[idx][slot] = self.buckets[idx][slot], cur_fp
            idx = self._alt_index(idx, cur_fp)
            if len(self.buckets[idx]) < self.bucket_size:
                self.buckets[idx].append(cur_fp)
                self.count += 1
                return True
        return False

    def lookup(self, item: str | bytes) -> bool:
        i1, fp = self._hash_item(item)
        if fp in self.buckets[i1]:
            return True
        i2 = self._alt_index(i1, fp)
        return fp in self.buckets[i2]

    def delete(self, item: str | bytes) -> bool:
        i1, fp = self._hash_item(item)
        if fp in self.buckets[i1]:
            self.buckets[i1].remove(fp)
            self.count -= 1
            return True
        i2 = self._alt_index(i1, fp)
        if fp in self.buckets[i2]:
            self.buckets[i2].remove(fp)
            self.count -= 1
            return True
        return False

    @property
    def load_factor(self) -> float:
        return self.count / (self.num_buckets * self.bucket_size)
