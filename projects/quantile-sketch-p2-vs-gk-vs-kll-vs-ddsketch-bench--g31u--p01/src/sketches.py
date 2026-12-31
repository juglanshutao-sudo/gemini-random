import math
import random
import sys
from typing import Dict, List, Tuple


class P2Quantile:
    """Jain-Chlamtac (1985) P-Square O(1)-space online quantile estimator."""

    def __init__(self, q: float):
        if not (0.0 < q < 1.0):
            raise ValueError("q must be in (0, 1)")
        self.q = q
        self.init_vals: List[float] = []
        self.n_seen = 0
        self.h: List[float] = []
        self.n: List[int] = []
        self.np_: List[float] = []
        self.dn: List[float] = [0.0, q / 2.0, q, (1.0 + q) / 2.0, 1.0]

    def add(self, x: float) -> None:
        self.n_seen += 1
        if len(self.init_vals) < 5:
            self.init_vals.append(float(x))
            if len(self.init_vals) == 5:
                self.h = sorted(self.init_vals)
                self.n = [1, 2, 3, 4, 5]
                self.np_ = [
                    1.0,
                    1.0 + 2.0 * self.q,
                    1.0 + 4.0 * self.q,
                    3.0 + 2.0 * self.q,
                    5.0,
                ]
            return

        if x < self.h[0]:
            self.h[0] = float(x)
            k = 0
        elif x < self.h[1]:
            k = 0
        elif x < self.h[2]:
            k = 1
        elif x < self.h[3]:
            k = 2
        elif x <= self.h[4]:
            k = 3
        else:
            self.h[4] = float(x)
            k = 3

        for i in range(k + 1, 5):
            self.n[i] += 1
        for i in range(5):
            self.np_[i] += self.dn[i]

        for i in range(1, 4):
            d = self.np_[i] - self.n[i]
            if (d >= 1.0 and self.n[i + 1] - self.n[i] > 1) or (
                d <= -1.0 and self.n[i - 1] - self.n[i] < -1
            ):
                s = 1 if d >= 0 else -1
                h_par = self._parabolic(i, s)
                if self.h[i - 1] < h_par < self.h[i + 1]:
                    self.h[i] = h_par
                else:
                    self.h[i] = self._linear(i, s)
                self.n[i] += s

    def _parabolic(self, i: int, d: int) -> float:
        n_im1, n_i, n_ip1 = self.n[i - 1], self.n[i], self.n[i + 1]
        h_im1, h_i, h_ip1 = self.h[i - 1], self.h[i], self.h[i + 1]
        term1 = (n_i - n_im1 + d) * (h_ip1 - h_i) / (n_ip1 - n_i)
        term2 = (n_ip1 - n_i - d) * (h_i - h_im1) / (n_i - n_im1)
        return h_i + (d / (n_ip1 - n_im1)) * (term1 + term2)

    def _linear(self, i: int, d: int) -> float:
        return self.h[i] + d * (self.h[i + d] - self.h[i]) / (self.n[i + d] - self.n[i])

    def quantile(self) -> float:
        if self.n_seen == 0:
            raise ValueError("empty sketch")
        if len(self.init_vals) < 5:
            s = sorted(self.init_vals)
            idx = min(len(s) - 1, max(0, int(round(self.q * (len(s) - 1)))))
            return s[idx]
        return self.h[2]

    def memory_units(self) -> int:
        return 5

    def memory_bytes(self) -> int:
        # 5 marker heights (f64) + 5 positions (i64) + 5 desired pos (f64) + 5 dn (f64) = 20 * 8B
        return 20 * 8


class GKSketch:
    """Greenwald-Khanna (2001) deterministic epsilon-approximate rank-error quantile summary."""

    def __init__(self, eps: float = 0.01):
        if not (0.0 < eps < 0.5):
            raise ValueError("eps must be in (0, 0.5)")
        self.eps = eps
        self.n = 0
        self.vals: List[float] = []
        self.gs: List[int] = []
        self.deltas: List[int] = []
        self._compress_interval = max(1, int(1.0 / (2.0 * eps)))

    def add(self, x: float) -> None:
        v = float(x)
        self.n += 1
        if not self.vals:
            self.vals.append(v)
            self.gs.append(1)
            self.deltas.append(0)
            return

        lo, hi = 0, len(self.vals)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.vals[mid] < v:
                lo = mid + 1
            else:
                hi = mid

        if lo == 0 or lo == len(self.vals):
            delta = 0
        else:
            delta = max(0, int(math.floor(2.0 * self.eps * self.n)) - 1)

        self.vals.insert(lo, v)
        self.gs.insert(lo, 1)
        self.deltas.insert(lo, delta)

        if self.n % self._compress_interval == 0:
            self.compress()

    def compress(self) -> None:
        if len(self.vals) <= 2:
            return
        thresh = int(math.floor(2.0 * self.eps * self.n))
        i = len(self.vals) - 2
        while i >= 1:
            if (
                self.gs[i] + self.gs[i + 1] + self.deltas[i + 1] <= thresh
                and self.deltas[i] >= self.deltas[i + 1]
            ):
                self.gs[i + 1] += self.gs[i]
                del self.vals[i]
                del self.gs[i]
                del self.deltas[i]
            i -= 1

    def quantile(self, q: float) -> float:
        if self.n == 0:
            raise ValueError("empty sketch")
        if q <= 0.0:
            return self.vals[0]
        if q >= 1.0:
            return self.vals[-1]
        # V2 fix (R1 #1): standard GK midpoint-rank selection within [target - tol, target + tol]
        # Prevents unconditional fallback to stream maximum when q + eps >= 1.0.
        target = q * self.n
        tol = self.eps * self.n
        r_min = 0
        best_idx = 0
        best_dist = float("inf")
        for i in range(len(self.vals)):
            r_min += self.gs[i]
            r_max = r_min + self.deltas[i]
            if r_min >= target - tol and r_max <= target + tol:
                mid = 0.5 * (r_min + r_max)
                dist = abs(mid - target)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
            elif r_max > target + tol and best_dist == float("inf"):
                return self.vals[max(0, i - 1)]
        if best_dist < float("inf"):
            return self.vals[best_idx]
        # Fallback: tuple with midpoint closest to target
        r_min = 0
        for i in range(len(self.vals)):
            r_min += self.gs[i]
            mid = r_min + 0.5 * self.deltas[i]
            dist = abs(mid - target)
            if dist < best_dist:
                best_dist = dist
                best_idx = i
        return self.vals[best_idx]

    def memory_units(self) -> int:
        return len(self.vals)

    def memory_bytes(self) -> int:
        # Each GK tuple stores (val: f64, g: i64, delta: i64) = 24 bytes
        return len(self.vals) * 24


class KLLSketch:
    """Karnin-Lang-Liberty (2016) randomized optimal-space quantile sketch with exact weight conservation."""

    def __init__(self, k: int = 128, c: float = 2.0 / 3.0, seed: int = 0):
        if k < 8:
            raise ValueError("k must be >= 8")
        self.k = k
        self.c = c
        self.rng = random.Random(seed)
        self.compactors: List[List[float]] = [[]]
        self.n = 0

    def _capacity(self, level: int) -> int:
        height = len(self.compactors)
        depth = height - 1 - level
        return max(2, int(math.ceil(self.k * (self.c ** depth))))

    def add(self, x: float) -> None:
        self.n += 1
        self.compactors[0].append(float(x))
        if len(self.compactors[0]) >= self._capacity(0):
            self._compact()

    def _compact(self) -> None:
        # V2 fix (R2 #1): preserve exact weight conservation sum((1<<lvl)*len(b)) == self.n
        # by keeping one leftover element when buffer length is odd, and looping until
        # all levels are strictly below capacity.
        while True:
            compacted = False
            for level in range(len(self.compactors)):
                if len(self.compactors[level]) >= self._capacity(level):
                    buf = sorted(self.compactors[level])
                    leftover: List[float] = []
                    if len(buf) % 2 == 1:
                        # Randomly retain either first or last element to stay unbiased
                        if self.rng.randint(0, 1) == 0:
                            leftover = [buf.pop()]
                        else:
                            leftover = [buf.pop(0)]
                    offset = self.rng.randint(0, 1)
                    promoted = buf[offset::2]
                    self.compactors[level] = leftover
                    if level + 1 >= len(self.compactors):
                        self.compactors.append([])
                    self.compactors[level + 1].extend(promoted)
                    compacted = True
                    break
            if not compacted:
                break

    def total_weight(self) -> int:
        return sum((1 << lvl) * len(buf) for lvl, buf in enumerate(self.compactors))

    def quantile(self, q: float) -> float:
        if self.n == 0:
            raise ValueError("empty sketch")
        weighted: List[Tuple[float, int]] = []
        for lvl, buf in enumerate(self.compactors):
            w = 1 << lvl
            for v in buf:
                weighted.append((v, w))
        weighted.sort(key=lambda t: t[0])
        total_w = sum(w for _, w in weighted)
        target = q * total_w
        acc = 0
        for v, w in weighted:
            acc += w
            if acc >= target:
                return v
        return weighted[-1][0]

    def memory_units(self) -> int:
        return sum(len(b) for b in self.compactors)

    def memory_bytes(self) -> int:
        # Each item is an 8-byte float64
        return self.memory_units() * 8


class DDSketch:
    """Masson-Rim-Lee (2019) DDSketch with relative-error guarantee and safe near-zero/overflow bounds."""

    def __init__(self, alpha: float = 0.01, min_value: float = 1e-300):
        if not (0.0 < alpha < 1.0):
            raise ValueError("alpha must be in (0, 1)")
        if min_value <= 0.0:
            raise ValueError("min_value must be > 0")
        self.alpha = alpha
        self.min_value = min_value
        self.gamma = (1.0 + alpha) / (1.0 - alpha)
        self.log_gamma = math.log(self.gamma)
        self.pos_buckets: Dict[int, int] = {}
        self.neg_buckets: Dict[int, int] = {}
        self.zero_count = 0
        self.n = 0

    def _key(self, x: float) -> int:
        return int(math.ceil(math.log(x) / self.log_gamma))

    def _val(self, k: int) -> float:
        # V2 fix (R2 #2): compute in log-space with IEEE-754 overflow clamp
        log_v = math.log(2.0 / (self.gamma + 1.0)) + k * self.log_gamma
        if log_v >= math.log(sys.float_info.max):
            return sys.float_info.max
        if log_v <= math.log(sys.float_info.min):
            return sys.float_info.min
        return math.exp(log_v)

    def add(self, x: float) -> None:
        v = float(x)
        self.n += 1
        if abs(v) < self.min_value:
            self.zero_count += 1
        elif v > 0:
            k = self._key(v)
            self.pos_buckets[k] = self.pos_buckets.get(k, 0) + 1
        else:
            k = self._key(-v)
            self.neg_buckets[k] = self.neg_buckets.get(k, 0) + 1

    def quantile(self, q: float) -> float:
        if self.n == 0:
            raise ValueError("empty sketch")
        rank = q * self.n
        acc = 0
        for k in sorted(self.neg_buckets.keys(), reverse=True):
            acc += self.neg_buckets[k]
            if acc >= rank:
                return -self._val(k)
        acc += self.zero_count
        if acc >= rank:
            return 0.0
        for k in sorted(self.pos_buckets.keys()):
            acc += self.pos_buckets[k]
            if acc >= rank:
                return self._val(k)
        if self.pos_buckets:
            return self._val(max(self.pos_buckets.keys()))
        return 0.0

    def memory_units(self) -> int:
        return len(self.pos_buckets) + len(self.neg_buckets) + (1 if self.zero_count else 0)

    def memory_bytes(self) -> int:
        # Each sparse bucket stores (key: i64, count: i64) = 16 bytes
        return self.memory_units() * 16
