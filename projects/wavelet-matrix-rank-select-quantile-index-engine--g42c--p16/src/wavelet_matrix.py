class _BitVector:
    def __init__(self, bits: list[int]):
        self.bits = bits
        self.n = len(bits)
        pref = [0] * (self.n + 1)
        s = 0
        for i, b in enumerate(bits):
            s += b
            pref[i + 1] = s
        self.pref = pref

    def rank1(self, end: int) -> int:
        return self.pref[end]

    def rank0(self, end: int) -> int:
        return end - self.pref[end]

    def select1(self, k: int) -> int:
        # 0-based k-th 1 bit via binary search over prefix sums
        if k < 0 or k >= self.pref[self.n]:
            return -1
        lo, hi = 0, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.pref[mid + 1] <= k:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def select0(self, k: int) -> int:
        # 0-based k-th 0 bit via binary search over prefix sums
        total0 = self.n - self.pref[self.n]
        if k < 0 or k >= total0:
            return -1
        lo, hi = 0, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if (mid + 1 - self.pref[mid + 1]) <= k:
                lo = mid + 1
            else:
                hi = mid
        return lo


def _check_int(val: int, name: str) -> None:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{name} must be an int (not bool)")


class WaveletMatrix:
    """Wavelet Matrix supporting O(log sigma) access, rank, select, quantile, and range_freq."""

    def __init__(self, data: list[int]):
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in data):
            raise ValueError("WaveletMatrix requires non-negative integers")
        self.n = len(data)
        self.max_val = max(data, default=0)
        self.bit_len = max(1, self.max_val.bit_length())
        self.levels: list[_BitVector] = []
        self.mid_zeros: list[int] = []
        cur = list(data)
        for shift in range(self.bit_len - 1, -1, -1):
            bits = [(x >> shift) & 1 for x in cur]
            bv = _BitVector(bits)
            self.levels.append(bv)
            zeros = [x for x, b in zip(cur, bits) if b == 0]
            ones = [x for x, b in zip(cur, bits) if b == 1]
            self.mid_zeros.append(len(zeros))
            cur = zeros + ones

    def access(self, idx: int) -> int:
        _check_int(idx, "idx")
        if not (0 <= idx < self.n):
            raise IndexError("idx out of range")
        val = 0
        pos = idx
        for lv, bv in enumerate(self.levels):
            bit = bv.bits[pos]
            val = (val << 1) | bit
            if bit == 0:
                pos = bv.rank0(pos)
            else:
                pos = self.mid_zeros[lv] + bv.rank1(pos)
        return val

    def rank(self, symbol: int, end: int) -> int:
        """Count occurrences of symbol in data[0:end]."""
        _check_int(symbol, "symbol")
        _check_int(end, "end")
        if not (0 <= end <= self.n):
            raise IndexError("end out of range")
        if symbol < 0 or symbol.bit_length() > self.bit_len:
            return 0
        l, r = 0, end
        for lv, bv in enumerate(self.levels):
            shift = self.bit_len - 1 - lv
            bit = (symbol >> shift) & 1
            if bit == 0:
                l = bv.rank0(l)
                r = bv.rank0(r)
            else:
                l = self.mid_zeros[lv] + bv.rank1(l)
                r = self.mid_zeros[lv] + bv.rank1(r)
        return r - l

    def select(self, symbol: int, k: int) -> int:
        """Return 0-based index of the k-th (0-indexed) occurrence of symbol, or -1 if absent."""
        _check_int(symbol, "symbol")
        _check_int(k, "k")
        if k < 0 or symbol < 0 or symbol.bit_length() > self.bit_len:
            return -1
        l, r = 0, self.n
        for lv, bv in enumerate(self.levels):
            shift = self.bit_len - 1 - lv
            bit = (symbol >> shift) & 1
            if bit == 0:
                l = bv.rank0(l)
                r = bv.rank0(r)
            else:
                l = self.mid_zeros[lv] + bv.rank1(l)
                r = self.mid_zeros[lv] + bv.rank1(r)
        if k >= r - l:
            return -1
        pos = l + k
        for lv in range(self.bit_len - 1, -1, -1):
            bv = self.levels[lv]
            shift = self.bit_len - 1 - lv
            bit = (symbol >> shift) & 1
            if bit == 0:
                pos = bv.select0(pos)
            else:
                pos = bv.select1(pos - self.mid_zeros[lv])
        return pos

    def quantile(self, l: int, r: int, k: int) -> int:
        """Return k-th smallest (0-indexed) value in data[l:r]."""
        _check_int(l, "l"); _check_int(r, "r"); _check_int(k, "k")
        if not (0 <= l < r <= self.n) or not (0 <= k < r - l):
            raise IndexError("invalid range or k")
        val = 0
        for lv, bv in enumerate(self.levels):
            z_l = bv.rank0(l)
            z_r = bv.rank0(r)
            zeros_in_range = z_r - z_l
            if k < zeros_in_range:
                val <<= 1
                l, r = z_l, z_r
            else:
                val = (val << 1) | 1
                k -= zeros_in_range
                l = self.mid_zeros[lv] + bv.rank1(l)
                r = self.mid_zeros[lv] + bv.rank1(r)
        return val

    def _range_freq_lt(self, l: int, r: int, upper: int) -> int:
        if upper <= 0 or l >= r:
            return 0
        if upper >= (1 << self.bit_len):
            return r - l
        cnt = 0
        for lv, bv in enumerate(self.levels):
            shift = self.bit_len - 1 - lv
            bit = (upper >> shift) & 1
            z_l = bv.rank0(l)
            z_r = bv.rank0(r)
            if bit == 0:
                l, r = z_l, z_r
            else:
                cnt += z_r - z_l
                l = self.mid_zeros[lv] + bv.rank1(l)
                r = self.mid_zeros[lv] + bv.rank1(r)
        return cnt

    def range_freq(self, l: int, r: int, lower: int, upper: int) -> int:
        """Count elements x in data[l:r] satisfying lower <= x < upper."""
        _check_int(l, "l"); _check_int(r, "r"); _check_int(lower, "lower"); _check_int(upper, "upper")
        if not (0 <= l <= r <= self.n):
            raise IndexError("invalid range [l, r]")
        if lower >= upper or l == r:
            return 0
        return self._range_freq_lt(l, r, upper) - self._range_freq_lt(l, r, lower)
