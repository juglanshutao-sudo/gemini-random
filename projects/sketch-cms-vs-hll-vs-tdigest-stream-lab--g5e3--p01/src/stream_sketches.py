"""Streaming approximation algorithms: CMS, CMS-CU, SpaceSaving, HyperLogLog, t-Digest, Reservoir."""
from __future__ import annotations
import heapq
import math
import random
from typing import Dict, List, Tuple


def _splitmix64(x: int) -> int:
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (x ^ (x >> 31)) & 0xFFFFFFFFFFFFFFFF


def _hash_item(item: int, seed: int) -> int:
    return _splitmix64((item & 0xFFFFFFFFFFFFFFFF) ^ seed)


class CountMinSketch:
    """Count-Min Sketch with optional Conservative Update (CMS-CU)."""

    def __init__(self, width: int, depth: int, conservative: bool = False):
        if width < 1 or depth < 1:
            raise ValueError("width and depth must be >= 1")
        self.width = width
        self.depth = depth
        self.conservative = conservative
        self.table = [[0] * width for _ in range(depth)]
        self.seeds = [_splitmix64(0x123456789ABCDEF0 + i * 0x9E3779B9) for i in range(depth)]
        self.total = 0

    def update(self, item: int, count: int = 1) -> None:
        if count < 0:
            raise ValueError("count must be non-negative")
        self.total += count
        idxs = [_hash_item(item, s) % self.width for s in self.seeds]
        if not self.conservative:
            for r, c in enumerate(idxs):
                self.table[r][c] += count
        else:
            min_val = min(self.table[r][c] for r, c in enumerate(idxs))
            target = min_val + count
            for r, c in enumerate(idxs):
                if self.table[r][c] < target:
                    self.table[r][c] = target

    def query(self, item: int) -> int:
        return min(self.table[r][_hash_item(item, s) % self.width] for r, s in enumerate(self.seeds))

    def memory_bytes(self) -> int:
        # 4-byte uint32 counters
        return self.width * self.depth * 4


class SpaceSaving:
    """Metwally et al. Space-Saving heavy-hitter frequency estimator."""

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.counts: Dict[int, int] = {}
        self.errors: Dict[int, int] = {}
        self._heap: List[Tuple[int, int, int]] = []  # (count, tie, item)
        self._seq = 0

    def update(self, item: int, count: int = 1) -> None:
        if count < 0:
            raise ValueError("count must be non-negative")
        if item in self.counts:
            self.counts[item] += count
            self._seq += 1
            heapq.heappush(self._heap, (self.counts[item], self._seq, item))
        elif len(self.counts) < self.capacity:
            self.counts[item] = count
            self.errors[item] = 0
            self._seq += 1
            heapq.heappush(self._heap, (count, self._seq, item))
        else:
            # Pop true minimum
            while True:
                min_c, _, min_item = heapq.heappop(self._heap)
                if min_item in self.counts and self.counts[min_item] == min_c:
                    break
            del self.counts[min_item]
            del self.errors[min_item]
            new_c = min_c + count
            self.counts[item] = new_c
            self.errors[item] = min_c
            self._seq += 1
            heapq.heappush(self._heap, (new_c, self._seq, item))

    def query(self, item: int) -> int:
        return self.counts.get(item, 0)

    def memory_bytes(self) -> int:
        # 24 bytes per tracked entry (key 8B + count 8B + err 8B)
        return self.capacity * 24


class HyperLogLog:
    """Flajolet et al. HyperLogLog cardinality estimator with Linear Counting small-range correction."""

    def __init__(self, precision: int = 10):
        if not (4 <= precision <= 16):
            raise ValueError("precision must be in [4, 16]")
        self.p = precision
        self.m = 1 << precision
        self.registers = bytearray(self.m)
        if self.m == 16:
            self.alpha = 0.673
        elif self.m == 32:
            self.alpha = 0.697
        elif self.m == 64:
            self.alpha = 0.709
        else:
            self.alpha = 0.7213 / (1.0 + 1.079 / self.m)

    def add(self, item: int) -> None:
        h = _hash_item(item, 0xCAFEBABE12345678)
        idx = h >> (64 - self.p)
        rem = (h << self.p) & 0xFFFFFFFFFFFFFFFF
        if rem == 0:
            rho = (64 - self.p) + 1
        else:
            rho = (64 - rem.bit_length()) + 1
        if rho > self.registers[idx]:
            self.registers[idx] = rho

    def count(self) -> float:
        inv_sum = sum(2.0 ** (-r) for r in self.registers)
        raw = self.alpha * (self.m ** 2) / inv_sum
        zeros = self.registers.count(0)
        if raw <= 2.5 * self.m and zeros > 0:
            return self.m * math.log(self.m / zeros)
        return raw

    def memory_bytes(self) -> int:
        return self.m


class TDigest:
    """Dunning's merging-centroid t-Digest for streaming tail quantiles."""

    def __init__(self, compression: float = 100.0):
        if compression < 10.0:
            raise ValueError("compression must be >= 10")
        self.compression = float(compression)
        self.centroids: List[List[float]] = []  # [mean, weight]
        self.total_weight: float = 0.0
        self._buffer: List[float] = []
        self._buf_limit = max(256, int(compression * 5))

    def _scale(self, q: float) -> float:
        q = min(max(q, 0.0), 1.0)
        return (self.compression / (2.0 * math.pi)) * math.asin(2.0 * q - 1.0)

    def add(self, x: float) -> None:
        self._buffer.append(float(x))
        if len(self._buffer) >= self._buf_limit:
            self.compress()

    def compress(self) -> None:
        if not self._buffer:
            return
        combined = self.centroids + [[x, 1.0] for x in self._buffer]
        self._buffer.clear()
        combined.sort(key=lambda c: c[0])
        total_w = sum(c[1] for c in combined)
        self.total_weight = total_w
        if total_w == 0:
            self.centroids = []
            return
        merged: List[List[float]] = []
        cur_mean, cur_w = combined[0][0], combined[0][1]
        weight_so_far = 0.0
        k_limit = self._scale(0.0) + 1.0
        for mean, w in combined[1:]:
            q_next = (weight_so_far + cur_w + w) / total_w
            if self._scale(q_next) <= k_limit:
                new_w = cur_w + w
                cur_mean = (cur_mean * cur_w + mean * w) / new_w
                cur_w = new_w
            else:
                merged.append([cur_mean, cur_w])
                weight_so_far += cur_w
                k_limit = self._scale(weight_so_far / total_w) + 1.0
                cur_mean, cur_w = mean, w
        merged.append([cur_mean, cur_w])
        self.centroids = merged

    def quantile(self, q: float) -> float:
        if not (0.0 <= q <= 1.0):
            raise ValueError("q must be in [0, 1]")
        self.compress()
        if not self.centroids:
            raise ValueError("empty digest")
        if len(self.centroids) == 1:
            return self.centroids[0][0]
        target = q * self.total_weight
        if target <= self.centroids[0][1] / 2.0:
            return self.centroids[0][0]
        cum = 0.0
        for i in range(len(self.centroids) - 1):
            m1, w1 = self.centroids[i]
            m2, w2 = self.centroids[i + 1]
            c1 = cum + w1 / 2.0
            c2 = cum + w1 + w2 / 2.0
            if target <= c2:
                frac = (target - c1) / max(c2 - c1, 1e-12)
                return m1 + frac * (m2 - m1)
            cum += w1
        return self.centroids[-1][0]

    def memory_bytes(self) -> int:
        # 16 bytes per centroid (mean float64 + weight float64)
        return max(len(self.centroids), int(self.compression)) * 16


class ReservoirSampler:
    """Algorithm R uniform reservoir sampler baseline."""

    def __init__(self, k: int, seed: int = 42):
        if k < 1:
            raise ValueError("k must be >= 1")
        self.k = k
        self.rng = random.Random(seed)
        self.sample: List[float] = []
        self.n = 0

    def add(self, x: float) -> None:
        self.n += 1
        if len(self.sample) < self.k:
            self.sample.append(float(x))
        else:
            j = self.rng.randint(1, self.n)
            if j <= self.k:
                self.sample[j - 1] = float(x)

    def quantile(self, q: float) -> float:
        if not self.sample:
            raise ValueError("empty reservoir")
        s = sorted(self.sample)
        idx = min(max(int(round(q * (len(s) - 1))), 0), len(s) - 1)
        return s[idx]

    def memory_bytes(self) -> int:
        return self.k * 8
