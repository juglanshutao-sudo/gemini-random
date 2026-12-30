import heapq
import statistics

# Fast universal 2-independent multiply-shift hashing (zero unbounded memoization cache!)
_A = (0x9E3779B97F4A7C15, 0xBF58476D1CE4E5B9, 0x94D049BB133111EB, 0xD6E8FEB86659FD93, 0xA0761D6478BD642F)
_B = (0x14057B7EF767814F, 0x2545F4914F6CDD1D, 0x5851F42D4C957F2D, 0x6C62272E07BB0142, 0xE7037ED1A0B428DB)
_MASK64 = (1 << 64) - 1

def _uhash(item, row, width):
    h = hash(item) & _MASK64
    v = ((_A[row % 5] * h + _B[row % 5]) & _MASK64)
    bucket = (v >> 16) % width
    sign = 1 if (v & 1) == 0 else -1
    return bucket, sign

class CountMinSketch:
    def __init__(self, width=102, depth=5, top_k_size=20):
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]
        self.top_k_size = top_k_size
        self._top = {}  # bounded O(top_k_size) candidate tracker (no oracle!)

    def update(self, item, count=1):
        est = None
        for r in range(self.depth):
            col, _ = _uhash(item, r, self.width)
            val = self.table[r][col] + count
            self.table[r][col] = val
            if est is None or val < est:
                est = val
        if item in self._top or len(self._top) < self.top_k_size:
            self._top[item] = est
        else:
            mk = min(self._top, key=self._top.get)
            if est > self._top[mk]:
                del self._top[mk]
                self._top[item] = est

    def query(self, item):
        return min(self.table[r][_uhash(item, r, self.width)[0]] for r in range(self.depth))

    def top_k(self, k):
        return sorted(self._top.items(), key=lambda kv: kv[1], reverse=True)[:k]

class CountSketch:
    def __init__(self, width=102, depth=5, top_k_size=20):
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]
        self.top_k_size = top_k_size
        self._top = {}

    def update(self, item, count=1):
        vals = []
        for r in range(self.depth):
            col, sgn = _uhash(item, r, self.width)
            self.table[r][col] += sgn * count
            vals.append(sgn * self.table[r][col])
        est = float(statistics.median(vals))
        if item in self._top or len(self._top) < self.top_k_size:
            self._top[item] = est
        else:
            mk = min(self._top, key=self._top.get)
            if est > self._top[mk]:
                del self._top[mk]
                self._top[item] = est

    def query(self, item):
        # Unbiased signed median estimator (no upward-biasing clamp!)
        vals = [sgn * self.table[r][col] for r in range(self.depth) for col, sgn in (_uhash(item, r, self.width),)]
        return float(statistics.median(vals))

    def top_k(self, k):
        return sorted(self._top.items(), key=lambda kv: kv[1], reverse=True)[:k]

class MisraGries:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self.counters = {}

    def update(self, item, count=1):
        rem = count
        while rem > 0:
            if item in self.counters:
                self.counters[item] += rem
                return
            if len(self.counters) < self.capacity:
                self.counters[item] = rem
                return
            min_v = min(self.counters.values())
            dec = min(rem, min_v)
            rem -= dec
            to_del = []
            for k in self.counters:
                self.counters[k] -= dec
                if self.counters[k] <= 0:
                    to_del.append(k)
            for k in to_del:
                del self.counters[k]

    def query(self, item):
        return self.counters.get(item, 0)

    def top_k(self, k):
        return sorted(self.counters.items(), key=lambda kv: kv[1], reverse=True)[:k]

class SpaceSaving:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self.counters = {}
        self.errors = {}
        self._heap = []  # lazy min-heap (count, item) for O(log k) eviction

    def update(self, item, count=1):
        if item in self.counters:
            self.counters[item] += count
            heapq.heappush(self._heap, (self.counters[item], item))
        elif len(self.counters) < self.capacity:
            self.counters[item] = count
            self.errors[item] = 0
            heapq.heappush(self._heap, (count, item))
        else:
            # Pop stale heap entries until true current min is found
            while True:
                min_v, min_k = heapq.heappop(self._heap)
                if self.counters.get(min_k) == min_v:
                    break
            del self.counters[min_k]
            del self.errors[min_k]
            new_v = min_v + count
            self.counters[item] = new_v
            self.errors[item] = min_v
            heapq.heappush(self._heap, (new_v, item))

    def query(self, item):
        return self.counters.get(item, 0)

    def query_error_bound(self, item):
        return self.errors.get(item, 0)

    def top_k(self, k):
        return sorted(self.counters.items(), key=lambda kv: kv[1], reverse=True)[:k]
