"""Consistent Hashing Simulator (V2): Virtual-Node Ring vs Jump Consistent Hash vs Google Maglev LUT."""
import bisect
import hashlib
import math
from collections import Counter


def _hash64(key, salt=b""):
    h = hashlib.blake2b(salt + str(key).encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "big")


def _is_prime(n: int) -> bool:
    if not isinstance(n, int) or n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


class VirtualNodeRing:
    def __init__(self, backends, vnodes=100):
        if not backends:
            raise ValueError("backends must be non-empty")
        if not isinstance(vnodes, int) or vnodes < 1:
            raise ValueError("vnodes must be an integer >= 1")
        self.ring = []
        self.map = {}
        for b in backends:
            for v in range(vnodes):
                h = _hash64(f"{b}#{v}")
                if h not in self.map:
                    self.ring.append(h)
                    self.map[h] = b
        self.ring.sort()

    def lookup(self, key):
        h = _hash64(key)
        idx = bisect.bisect_left(self.ring, h)
        if idx == len(self.ring):
            idx = 0
        return self.map[self.ring[idx]]


def jump_consistent_hash(key, num_buckets):
    """Lamping & Veach (2014) Jump Consistent Hash: O(ln N) time, O(1) memory."""
    if num_buckets <= 0:
        raise ValueError("num_buckets must be positive")
    k = _hash64(key)
    b = -1
    j = 0
    while j < num_buckets:
        b = j
        k = ((k * 2862933555777941757) + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((k >> 33) + 1)))
    return b


class MaglevHash:
    """Google Maglev Consistent Hashing LUT (Eisenbud et al., NSDI 2016)."""
    def __init__(self, backends, table_size=65537):
        if not backends:
            raise ValueError("backends must be non-empty")
        if not _is_prime(table_size):
            raise ValueError(f"table_size must be a prime integer >= 2 (got {table_size})")
        self.backends = list(backends)
        self.M = table_size
        self.lut = self._build_lut()

    def _build_lut(self):
        n = len(self.backends)
        M = self.M
        offsets = [_hash64(b, b"off") % M for b in self.backends]
        skips = [(_hash64(b, b"skp") % (M - 1)) + 1 for b in self.backends]
        next_idx = [0] * n
        entry = [-1] * M
        filled = 0
        while filled < M:
            for i in range(n):
                c = (offsets[i] + next_idx[i] * skips[i]) % M
                while entry[c] != -1:
                    next_idx[i] += 1
                    c = (offsets[i] + next_idx[i] * skips[i]) % M
                entry[c] = i
                next_idx[i] += 1
                filled += 1
                if filled == M:
                    break
        return [self.backends[i] for i in entry]

    def lookup(self, key):
        return self.lut[_hash64(key) % self.M]


def evaluate_hashers(n_backends=16, n_keys=20000):
    backends = [f"node-{i:02d}" for i in range(n_backends)]
    backends_minus1 = backends[:-1]
    keys = [f"req-{k}" for k in range(n_keys)]

    ring1, ring2 = VirtualNodeRing(backends, vnodes=100), VirtualNodeRing(backends_minus1, vnodes=100)
    mag1, mag2 = MaglevHash(backends, table_size=65537), MaglevHash(backends_minus1, table_size=65537)

    results = {}
    for name, fn1, fn2 in [
        ("VirtualNodeRing(100)", ring1.lookup, ring2.lookup),
        ("JumpConsistentHash", lambda k: backends[jump_consistent_hash(k, n_backends)], lambda k: backends_minus1[jump_consistent_hash(k, n_backends - 1)]),
        ("Maglev(65537)", mag1.lookup, mag2.lookup),
    ]:
        a1 = [fn1(k) for k in keys]
        a2 = [fn2(k) for k in keys]
        counts = Counter(a1)
        mean = n_keys / n_backends
        cv = math.sqrt(sum((counts[b] - mean) ** 2 for b in backends) / n_backends) / mean
        moved = sum(1 for x, y in zip(a1, a2) if x != y) / n_keys
        results[name] = {"load_cv": round(cv, 4), "churn_rate": round(moved, 4), "ideal_churn": round(1.0 / n_backends, 4)}
    return results


if __name__ == "__main__":
    print(evaluate_hashers())
