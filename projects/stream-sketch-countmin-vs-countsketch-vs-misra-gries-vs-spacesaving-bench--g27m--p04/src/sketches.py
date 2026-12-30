import hashlib
import statistics

def _hash_pair(key_bytes, seed, width):
    h = hashlib.blake2b(key_bytes, digest_size=8, person=seed.to_bytes(4, "little")).digest()
    val = int.from_bytes(h, "little")
    bucket = val % width
    sign = 1 if ((val >> 63) & 1) == 0 else -1
    return bucket, sign

class CountMinSketch:
    def __init__(self, width=256, depth=4):
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]
        self._cache = {}

    def _idx(self, item):
        res = self._cache.get(item)
        if res is None:
            b = str(item).encode("utf-8")
            res = tuple(_hash_pair(b, r, self.width)[0] for r in range(self.depth))
            self._cache[item] = res
        return res

    def update(self, item, count=1):
        idxs = self._idx(item)
        for r in range(self.depth):
            self.table[r][idxs[r]] += count

    def query(self, item):
        idxs = self._idx(item)
        return min(self.table[r][idxs[r]] for r in range(self.depth))

class CountSketch:
    def __init__(self, width=256, depth=4):
        self.width = width
        self.depth = depth
        self.table = [[0] * width for _ in range(depth)]
        self._cache = {}

    def _idx_sign(self, item):
        res = self._cache.get(item)
        if res is None:
            b = str(item).encode("utf-8")
            res = tuple(_hash_pair(b, r + 100, self.width) for r in range(self.depth))
            self._cache[item] = res
        return res

    def update(self, item, count=1):
        pairs = self._idx_sign(item)
        for r in range(self.depth):
            col, sgn = pairs[r]
            self.table[r][col] += sgn * count

    def query(self, item):
        pairs = self._idx_sign(item)
        vals = [sgn * self.table[r][col] for r, (col, sgn) in enumerate(pairs)]
        return max(0.0, float(statistics.median(vals)))

class MisraGries:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self.counters = {}

    def update(self, item, count=1):
        if item in self.counters:
            self.counters[item] += count
        elif len(self.counters) < self.capacity:
            self.counters[item] = count
        else:
            # Decrement all by min(count, min_val)
            min_v = min(self.counters.values())
            dec = min(count, min_v)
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

    def update(self, item, count=1):
        if item in self.counters:
            self.counters[item] += count
        elif len(self.counters) < self.capacity:
            self.counters[item] = count
            self.errors[item] = 0
        else:
            min_k = min(self.counters, key=self.counters.get)
            min_v = self.counters.pop(min_k)
            self.errors.pop(min_k)
            self.counters[item] = min_v + count
            self.errors[item] = min_v

    def query(self, item):
        return self.counters.get(item, 0)

    def top_k(self, k):
        return sorted(self.counters.items(), key=lambda kv: kv[1], reverse=True)[:k]
