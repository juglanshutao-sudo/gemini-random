"""In-memory cache eviction policies (V2): LRU, LFU-DA (aged), W-TinyLFU, S3-FIFO (SOSP'23), and Belady's MIN."""
from __future__ import annotations
from collections import OrderedDict, deque
import heapq
from typing import Dict, List


class LRUCache:
    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._od: OrderedDict[int, None] = OrderedDict()

    def access(self, key: int) -> bool:
        if key in self._od:
            self._od.move_to_end(key)
            return True
        if len(self._od) >= self.capacity:
            self._od.popitem(last=False)
        self._od[key] = None
        return False

    def metadata_bytes(self) -> int:
        return self.capacity * 16

    def __len__(self) -> int:
        return len(self._od)


class LFUDACache:
    """Aged LFU (periodic frequency halving) to avoid un-aged strawman collapse on shifting working sets."""

    def __init__(self, capacity: int, decay_window: int | None = None):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.decay_window = max(256, capacity * 10) if decay_window is None else decay_window
        self.ops = 0
        self.key_freq: Dict[int, int] = {}
        self.freq_buckets: Dict[int, OrderedDict[int, None]] = {}
        self.min_freq = 0

    def _decay(self) -> None:
        new_buckets: Dict[int, OrderedDict[int, None]] = {}
        new_min = 1 << 30
        for f, od in self.freq_buckets.items():
            nf = max(1, f >> 1)
            if nf < new_min:
                new_min = nf
            b = new_buckets.setdefault(nf, OrderedDict())
            for k in od:
                self.key_freq[k] = nf
                b[k] = None
        self.freq_buckets = new_buckets
        self.min_freq = new_min if new_buckets else 0

    def access(self, key: int) -> bool:
        self.ops += 1
        if self.ops >= self.decay_window:
            self.ops = 0
            self._decay()
        if key in self.key_freq:
            f = self.key_freq[key]
            del self.freq_buckets[f][key]
            if not self.freq_buckets[f]:
                del self.freq_buckets[f]
                if self.min_freq == f:
                    self.min_freq = min(self.freq_buckets.keys(), default=f + 1)
            nf = f + 1
            self.key_freq[key] = nf
            self.freq_buckets.setdefault(nf, OrderedDict())[key] = None
            self.min_freq = min(self.min_freq, nf)
            return True
        if len(self.key_freq) >= self.capacity:
            evict_k, _ = self.freq_buckets[self.min_freq].popitem(last=False)
            if not self.freq_buckets[self.min_freq]:
                del self.freq_buckets[self.min_freq]
            del self.key_freq[evict_k]
        self.key_freq[key] = 1
        self.freq_buckets.setdefault(1, OrderedDict())[key] = None
        self.min_freq = 1
        return False

    def metadata_bytes(self) -> int:
        return self.capacity * 24

    def __len__(self) -> int:
        return len(self.key_freq)


class _TinySketch:
    def __init__(self, sample_size: int):
        self.width = max(64, 1 << (sample_size - 1).bit_length())
        self.mask = self.width - 1
        self.rows = [bytearray(self.width) for _ in range(4)]
        self.seeds = (0x9E3779B1, 0x85EBCA77, 0xC2B2AE3D, 0x27D4EB2F)
        self.adds = 0
        self.reset_at = max(256, sample_size * 10)

    def _idx(self, key: int, s: int) -> int:
        h = ((key ^ s) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        return (h ^ (h >> 27)) & self.mask

    def increment(self, key: int) -> None:
        self.adds += 1
        for r, s in enumerate(self.seeds):
            i = self._idx(key, s)
            if self.rows[r][i] < 15:
                self.rows[r][i] += 1
        if self.adds >= self.reset_at:
            self.adds >>= 1
            for row in self.rows:
                for i in range(self.width):
                    row[i] >>= 1

    def estimate(self, key: int) -> int:
        return min(self.rows[r][self._idx(key, s)] for r, s in enumerate(self.seeds))


class WTinyLFUCache:
    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.win_cap = max(1, int(capacity * 0.01)) if capacity >= 4 else 1
        main_cap = max(0, capacity - self.win_cap)
        self.prot_cap = int(main_cap * 0.8)
        self.prob_cap = main_cap - self.prot_cap
        self.window: OrderedDict[int, None] = OrderedDict()
        self.prob: OrderedDict[int, None] = OrderedDict()
        self.prot: OrderedDict[int, None] = OrderedDict()
        self.sketch = _TinySketch(capacity)

    def access(self, key: int) -> bool:
        self.sketch.increment(key)
        if key in self.window:
            self.window.move_to_end(key)
            return True
        if key in self.prot:
            self.prot.move_to_end(key)
            return True
        if key in self.prob:
            del self.prob[key]
            if self.prot_cap > 0:
                self.prot[key] = None
                if len(self.prot) > self.prot_cap:
                    demoted, _ = self.prot.popitem(last=False)
                    self.prob[demoted] = None
            else:
                self.prob[key] = None
            return True
        self.window[key] = None
        if len(self.window) > self.win_cap:
            cand, _ = self.window.popitem(last=False)
            if self.prob_cap + self.prot_cap == 0:
                return False
            if len(self.prob) + len(self.prot) < self.prob_cap + self.prot_cap:
                self.prob[cand] = None
            else:
                victim = next(iter(self.prob)) if self.prob else next(iter(self.prot))
                if self.sketch.estimate(cand) > self.sketch.estimate(victim):
                    if self.prob:
                        self.prob.popitem(last=False)
                        self.prob[cand] = None
                    else:
                        self.prot.popitem(last=False)
                        self.prot[cand] = None
        return False

    def metadata_bytes(self) -> int:
        return self.capacity * 16 + self.sketch.width * 2  # 4 rows * 4 bits = 2B/col

    def __len__(self) -> int:
        return len(self.window) + len(self.prob) + len(self.prot)


class S3FIFOCache:
    """Yang et al. (SOSP'23) S3-FIFO with faithful evictS() loop."""

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.s_cap = max(1, int(capacity * 0.1)) if capacity >= 2 else 1
        self.m_cap = max(0, capacity - self.s_cap)
        self.g_cap = capacity
        self.small: deque[int] = deque()
        self.main: deque[int] = deque()
        self.ghost: OrderedDict[int, None] = OrderedDict()
        self.freq: Dict[int, int] = {}

    def _evict_main(self) -> None:
        while self.main:
            k = self.main.popleft()
            f = self.freq.get(k, 0)
            if f > 0:
                self.freq[k] = f - 1
                self.main.append(k)
            else:
                self.freq.pop(k, None)
                return

    def _evict_small(self) -> None:
        while self.small:
            k = self.small.popleft()
            f = self.freq.get(k, 0)
            if f > 0 and self.m_cap > 0:
                self.freq[k] = 0
                if len(self.main) >= self.m_cap:
                    self._evict_main()
                self.main.append(k)
                if len(self.small) < self.s_cap:
                    return
            else:
                self.freq.pop(k, None)
                if self.g_cap > 0:
                    self.ghost[k] = None
                    if len(self.ghost) > self.g_cap:
                        self.ghost.popitem(last=False)
                return

    def access(self, key: int) -> bool:
        if key in self.freq:
            if self.freq[key] < 3:
                self.freq[key] += 1
            return True
        if key in self.ghost and self.m_cap > 0:
            del self.ghost[key]
            if len(self.main) >= self.m_cap:
                self._evict_main()
            self.main.append(key)
            self.freq[key] = 0
        else:
            if len(self.small) >= self.s_cap:
                self._evict_small()
            self.small.append(key)
            self.freq[key] = 0
        return False

    def metadata_bytes(self) -> int:
        return self.capacity * 16 + self.g_cap * 8

    def __len__(self) -> int:
        return len(self.freq)


def belady_min_hits(trace: List[int], capacity: int, warmup: int = 0) -> int:
    """Offline Belady's MIN optimal cache oracle (O(N log C))."""
    n = len(trace)
    next_use = [n + 1] * n
    last_pos: Dict[int, int] = {}
    for i in range(n - 1, -1, -1):
        k = trace[i]
        if k in last_pos:
            next_use[i] = last_pos[k]
        last_pos[k] = i
    resident = set()
    max_heap: List[tuple[int, int]] = []  # (-next_pos, key)
    hits = 0
    for i, k in enumerate(trace):
        nu = next_use[i]
        if k in resident:
            if i >= warmup:
                hits += 1
            heapq.heappush(max_heap, (-nu, k))
        else:
            if len(resident) >= capacity:
                while max_heap:
                    neg_p, cand = heapq.heappop(max_heap)
                    if cand in resident:
                        resident.remove(cand)
                        break
            resident.add(k)
            heapq.heappush(max_heap, (-nu, k))
    return hits
