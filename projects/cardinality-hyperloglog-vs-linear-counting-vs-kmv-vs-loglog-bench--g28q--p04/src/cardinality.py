import hashlib, heapq, math

def _splitmix64(x, seed):
    if not isinstance(x, int):
        h = hashlib.blake2b(str(x).encode("utf-8"), digest_size=8).digest()
        xi = int.from_bytes(h, "little")
    else:
        xi = x & 0xFFFFFFFFFFFFFFFF
    # Multiplicative XOR seed mixing so sequential x ranges are truly independent across seeds
    s_mix = ((seed + 1) * 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = (xi ^ s_mix) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF

def _clz_bits(val, width):
    if val == 0:
        return width + 1
    return width - val.bit_length() + 1

class HyperLogLog:
    def __init__(self, p=10, seed=1):
        if not (4 <= p <= 16):
            raise ValueError("p must be in [4, 16]")
        self.p = p
        self.m = 1 << p
        self.registers = bytearray(self.m)
        self.seed = seed
        alpha_table = {16: 0.673, 32: 0.697, 64: 0.709}
        self.alpha = alpha_table.get(self.m, 0.7213 / (1.0 + 1.079 / self.m))

    def add(self, x):
        h = _splitmix64(x, self.seed)
        idx = h >> (64 - self.p)
        w = h & ((1 << (64 - self.p)) - 1)
        rho = _clz_bits(w, 64 - self.p)
        if rho > self.registers[idx]:
            self.registers[idx] = rho

    def estimate(self):
        z = sum(2.0 ** (-r) for r in self.registers)
        raw = self.alpha * self.m * self.m / z
        if raw <= 2.5 * self.m:
            v = self.registers.count(0)
            if v > 0:
                return self.m * math.log(self.m / v)
        return raw

class LogLog:
    def __init__(self, p=10, seed=1, small_range_lc=True):
        if not (4 <= p <= 16):
            raise ValueError("p must be in [4, 16]")
        self.p = p
        self.m = 1 << p
        self.registers = bytearray(self.m)
        self.seed = seed
        self.alpha = 0.39701
        self.small_range_lc = small_range_lc

    def add(self, x):
        h = _splitmix64(x, self.seed)
        idx = h >> (64 - self.p)
        w = h & ((1 << (64 - self.p)) - 1)
        rho = _clz_bits(w, 64 - self.p)
        if rho > self.registers[idx]:
            self.registers[idx] = rho

    def estimate(self):
        avg = sum(self.registers) / self.m
        raw = self.alpha * self.m * (2.0 ** avg)
        if self.small_range_lc and raw <= 2.5 * self.m:
            v = self.registers.count(0)
            if v > 0:
                return self.m * math.log(self.m / v)
        return raw

class LinearCounting:
    def __init__(self, num_bits=8192, seed=1):
        if num_bits < 8:
            raise ValueError("num_bits must be >= 8")
        self.m = num_bits
        self.bits = bytearray((num_bits + 7) // 8)
        self.seed = seed

    def add(self, x):
        h = _splitmix64(x, self.seed) % self.m
        self.bits[h >> 3] |= (1 << (h & 7))

    def estimate(self):
        ones = sum(bin(b).count("1") for b in self.bits)
        zeros = self.m - ones
        if zeros <= 0:
            return self.m * math.log(self.m)
        return -self.m * math.log(zeros / self.m)

class KMV:
    def __init__(self, k=128, seed=1):
        if k < 2:
            raise ValueError("k must be >= 2")
        self.k = k
        self.seed = seed
        self.heap = []
        self.seen = set()

    def add(self, x):
        h = _splitmix64(x, self.seed)
        if h in self.seen:
            return
        if len(self.heap) < self.k:
            heapq.heappush(self.heap, -h)
            self.seen.add(h)
        elif h < -self.heap[0]:
            old = -heapq.heapreplace(self.heap, -h)
            self.seen.remove(old)
            self.seen.add(h)

    def estimate(self):
        if len(self.heap) < self.k:
            return float(len(self.heap))
        kth = ((-self.heap[0]) + 1.0) / float(1 << 64)
        return (self.k - 1) / kth
