import bisect
import math
import random
from typing import Dict, List, Sequence


class P2Quantile:
    """Jain & Chlamtac (1985) P-squared single-quantile O(1)-space estimator."""

    def __init__(self, q: float):
        if not (0.0 < q < 1.0):
            raise ValueError("q must be in (0, 1)")
        self.q = float(q)
        self.initial: List[float] = []
        self.n_seen = 0
        self.q_heights: List[float] = []
        self.n_pos: List[int] = []
        self.np_des: List[float] = []
        self.dn: List[float] = [0.0, self.q / 2.0, self.q, (1.0 + self.q) / 2.0, 1.0]

    def add(self, x: float) -> None:
        x = float(x)
        self.n_seen += 1
        if len(self.initial) < 5:
            self.initial.append(x)
            if len(self.initial) == 5:
                self.q_heights = sorted(self.initial)
                self.n_pos = [1, 2, 3, 4, 5]
                q = self.q
                self.np_des = [1.0, 1.0 + 2.0 * q, 1.0 + 4.0 * q, 3.0 + 2.0 * q, 5.0]
            return

        qh = self.q_heights
        np_ = self.n_pos
        if x < qh[0]:
            qh[0] = x
            k = 0
        elif x < qh[1]:
            k = 0
        elif x < qh[2]:
            k = 1
        elif x < qh[3]:
            k = 2
        elif x <= qh[4]:
            k = 3
        else:
            qh[4] = x
            k = 3

        for i in range(k + 1, 5):
            np_[i] += 1
        for i in range(5):
            self.np_des[i] += self.dn[i]

        for i in range(1, 4):
            d = self.np_des[i] - np_[i]
            if (d >= 1.0 and np_[i + 1] - np_[i] > 1) or (d <= -1.0 and np_[i - 1] - np_[i] < -1):
                ds = 1 if d >= 0 else -1
                # Parabolic prediction
                denom = np_[i + 1] - np_[i - 1]
                q_new = qh[i] + (ds / denom) * (
                    (np_[i] - np_[i - 1] + ds) * (qh[i + 1] - qh[i]) / (np_[i + 1] - np_[i])
                    + (np_[i + 1] - np_[i] - ds) * (qh[i] - qh[i - 1]) / (np_[i] - np_[i - 1])
                )
                if qh[i - 1] < q_new < qh[i + 1]:
                    qh[i] = q_new
                else:
                    qh[i] = qh[i] + ds * (qh[i + ds] - qh[i]) / (np_[i + ds] - np_[i])
                np_[i] += ds

    def quantile(self) -> float:
        if not self.n_seen:
            return float("nan")
        if len(self.initial) < 5:
            s = sorted(self.initial)
            idx = min(len(s) - 1, max(0, int(round(self.q * (len(s) - 1)))))
            return s[idx]
        return self.q_heights[2]

    def memory_units(self) -> int:
        return 5


class GKSketch:
    """Greenwald-Khanna (2001) deterministic epsilon-approximate quantile summary."""

    def __init__(self, eps: float = 0.01):
        if not (0.0 < eps < 0.5):
            raise ValueError("eps must be in (0, 0.5)")
        self.eps = float(eps)
        self.n = 0
        # Sorted parallel lists: vals[i], gs[i], deltas[i]
        self.vals: List[float] = []
        self.gs: List[int] = []
        self.deltas: List[int] = []
        self._compress_interval = max(1, int(1.0 / (2.0 * self.eps)))

    def add(self, x: float) -> None:
        x = float(x)
        if self.n == 0:
            self.vals.append(x)
            self.gs.append(1)
            self.deltas.append(0)
            self.n = 1
            return

        idx = bisect.bisect_right(self.vals, x)
        if idx == 0 or idx == len(self.vals):
            delta = 0
        else:
            delta = max(0, int(math.floor(2.0 * self.eps * self.n)) - 1)
        self.vals.insert(idx, x)
        self.gs.insert(idx, 1)
        self.deltas.insert(idx, delta)
        self.n += 1

        if self.n % self._compress_interval == 0:
            self._compress()

    def _compress(self) -> None:
        if len(self.vals) < 3:
            return
        limit = int(math.floor(2.0 * self.eps * self.n))
        i = len(self.vals) - 2
        while i >= 1:
            if self.gs[i] + self.gs[i + 1] + self.deltas[i + 1] <= limit:
                self.gs[i + 1] += self.gs[i]
                del self.vals[i]
                del self.gs[i]
                del self.deltas[i]
            i -= 1

    def quantile(self, q: float) -> float:
        if self.n == 0:
            return float("nan")
        if q <= 0.0:
            return self.vals[0]
        if q >= 1.0:
            return self.vals[-1]
        target = q * self.n
        tol = self.eps * self.n
        r_min = 0
        for i in range(len(self.vals)):
            r_min += self.gs[i]
            r_max = r_min + self.deltas[i]
            if r_max > target + tol:
                return self.vals[max(0, i - 1)]
        return self.vals[-1]

    def memory_units(self) -> int:
        return len(self.vals)


class KLLSketch:
    """Karnin-Lang-Liberty (2016) randomized compactor-hierarchy quantile sketch."""

    def __init__(self, k: int = 128, c: float = 2.0 / 3.0, seed: int = 0):
        self.k = max(8, int(k))
        self.c = float(c)
        self.rng = random.Random(seed)
        self.compactors: List[List[float]] = [[]]
        self.n = 0

    def _capacity(self, level: int) -> int:
        height = len(self.compactors)
        cap = int(math.ceil(self.k * (self.c ** (height - 1 - level))))
        return max(2, cap)

    def add(self, x: float) -> None:
        self.compactors[0].append(float(x))
        self.n += 1
        if len(self.compactors[0]) >= self._capacity(0):
            self._compact()

    def _compact(self) -> None:
        level = 0
        while level < len(self.compactors):
            if len(self.compactors[level]) >= self._capacity(level):
                if level + 1 == len(self.compactors):
                    self.compactors.append([])
                buf = sorted(self.compactors[level])
                offset = self.rng.randint(0, 1)
                promoted = buf[offset::2]
                self.compactors[level] = []
                self.compactors[level + 1].extend(promoted)
            level += 1

    def quantile(self, q: float) -> float:
        if self.n == 0:
            return float("nan")
        items = []
        total_w = 0
        for lvl, buf in enumerate(self.compactors):
            w = 1 << lvl
            for v in buf:
                items.append((v, w))
                total_w += w
        items.sort(key=lambda t: t[0])
        target = q * total_w
        cum = 0
        for v, w in items:
            cum += w
            if cum >= target:
                return v
        return items[-1][0]

    def memory_units(self) -> int:
        return sum(len(b) for b in self.compactors)


class DDSketch:
    """Masson-Rim-Lee (2019) logarithmic-bucket relative-error quantile sketch."""

    def __init__(self, alpha: float = 0.01):
        if not (0.0 < alpha < 1.0):
            raise ValueError("alpha must be in (0, 1)")
        self.alpha = float(alpha)
        self.gamma = (1.0 + self.alpha) / (1.0 - self.alpha)
        self.log_gamma = math.log(self.gamma)
        self.pos_buckets: Dict[int, int] = {}
        self.neg_buckets: Dict[int, int] = {}
        self.zero_count = 0
        self.n = 0

    def _key(self, v: float) -> int:
        return int(math.ceil(math.log(v) / self.log_gamma))

    def _val(self, k: int) -> float:
        return 2.0 * (self.gamma ** k) / (self.gamma + 1.0)

    def add(self, x: float) -> None:
        x = float(x)
        self.n += 1
        if x > 1e-12:
            k = self._key(x)
            self.pos_buckets[k] = self.pos_buckets.get(k, 0) + 1
        elif x < -1e-12:
            k = self._key(-x)
            self.neg_buckets[k] = self.neg_buckets.get(k, 0) + 1
        else:
            self.zero_count += 1

    def quantile(self, q: float) -> float:
        if self.n == 0:
            return float("nan")
        rank = q * (self.n - 1)
        cum = 0
        for k in sorted(self.neg_buckets.keys(), reverse=True):
            cum += self.neg_buckets[k]
            if cum > rank:
                return -self._val(k)
        cum += self.zero_count
        if cum > rank:
            return 0.0
        for k in sorted(self.pos_buckets.keys()):
            cum += self.pos_buckets[k]
            if cum > rank:
                return self._val(k)
        if self.pos_buckets:
            return self._val(max(self.pos_buckets.keys()))
        return 0.0

    def memory_units(self) -> int:
        return len(self.pos_buckets) + len(self.neg_buckets) + (1 if self.zero_count else 0)
