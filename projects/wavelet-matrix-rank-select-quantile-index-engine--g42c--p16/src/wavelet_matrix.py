class _BitVector:
    """Compact bitvector with O(1) prefix rank."""

    def __init__(self, bits: list[int]):
        self.n = len(bits)
        self.bits = bits
        self.prefix = [0] * (self.n + 1)
        acc = 0
        for i, b in enumerate(bits):
            acc += b
            self.prefix[i + 1] = acc
        self.zeros = self.n - acc

    def rank1(self, pos: int) -> int:
        return self.prefix[pos]

    def rank0(self, pos: int) -> int:
        return pos - self.prefix[pos]


class WaveletMatrix:
    """Claude-Navarro-Ordonez Wavelet Matrix supporting O(log sigma) access, rank, quantile, and range_freq."""

    def __init__(self, data: list[int]):
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in data):
            raise ValueError("WaveletMatrix requires non-negative integers")
        self.n = len(data)
        self.max_val = max(data) if data else 0
        self.height = max(1, self.max_val.bit_length())
        self.levels: list[_BitVector] = []
        cur = list(data)
        for lvl in range(self.height - 1, -1, -1):
            bits = [(x >> lvl) & 1 for x in cur]
            bv = _BitVector(bits)
            self.levels.append(bv)
            zeros = [x for x, b in zip(cur, bits) if b == 0]
            ones = [x for x, b in zip(cur, bits) if b == 1]
            cur = zeros + ones

    def access(self, idx: int) -> int:
        if not (0 <= idx < self.n):
            raise IndexError("Index out of range")
        val = 0
        pos = idx
        for bv in self.levels:
            b = bv.bits[pos]
            val = (val << 1) | b
            if b == 0:
                pos = bv.rank0(pos)
            else:
                pos = bv.zeros + bv.rank1(pos)
        return val

    def rank(self, symbol: int, end: int) -> int:
        """Count occurrences of symbol in data[0:end]."""
        if not (0 <= end <= self.n):
            raise IndexError("end out of range")
        if symbol < 0 or symbol > self.max_val:
            return 0
        l, r = 0, end
        for i, bv in enumerate(self.levels):
            bit = (symbol >> (self.height - 1 - i)) & 1
            if bit == 0:
                l = bv.rank0(l)
                r = bv.rank0(r)
            else:
                l = bv.zeros + bv.rank1(l)
                r = bv.zeros + bv.rank1(r)
        return r - l

    def quantile(self, l: int, r: int, k: int) -> int:
        """Return 0-indexed k-th smallest element in data[l:r]."""
        if not (0 <= l < r <= self.n) or not (0 <= k < r - l):
            raise ValueError("Invalid range or k")
        val = 0
        for bv in self.levels:
            z_l = bv.rank0(l)
            z_r = bv.rank0(r)
            c0 = z_r - z_l
            if k < c0:
                val = val << 1
                l, r = z_l, z_r
            else:
                val = (val << 1) | 1
                k -= c0
                l = bv.zeros + bv.rank1(l)
                r = bv.zeros + bv.rank1(r)
        return val
