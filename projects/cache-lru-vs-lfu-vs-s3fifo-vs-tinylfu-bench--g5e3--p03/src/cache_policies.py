"""In-memory cache eviction policies: LRU, LFU, W-TinyLFU, and S3-FIFO."""
from __future__ import annotations
from collections import OrderedDict, deque
from typing import Dict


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

    def __len__(self) -> int:
        return len(self._od)


class LFUCache:
    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.key_freq: Dict[int, int] = {}
        self.freq_buckets: Dict[int, OrderedDict[int, None]] = {}
        self.min_freq = 0

    def access(self, key: int) -> bool:
        if key in self.key_freq:
            f = self.key_freq[key]
            del self.freq_buckets[f][key]
            if not self.freq_buckets[f]:
                del self.freq_buckets[f]
                if self.min_freq == f:
                    self.min_freq += 1
            nf = f + 1
            self.key_freq[key] = nf
            self.freq_buckets.setdefault(nf, OrderedDict())[key] = None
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

    def __len__(self) -> int:
        return len(self.key_freq)


class _TinySketch:
    """4-bit Count-Min Sketch with periodic halving reset for W-TinyLFU."""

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
    """W-TinyLFU: 1% Window LRU + 4-bit CMS admission filter + SLRU main cache."""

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
            self.prot[key] = None
            if len(self.prot) > self.prot_cap:
                demoted, _ = self.prot.popitem(last=False)
                self.prob[demoted] = None
            return True

        # Miss: insert into window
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

    def __len__(self) -> int:
        return len(self.window) + len(self.prob) + len(self.prot)


class S3FIFOCache:
    """Yang et al. (SOSP'23) S3-FIFO: Small FIFO (10%), Main FIFO (90%), Ghost FIFO."""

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
        # Miss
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

    def __len__(self) -> int:
        return len(self.freq)
