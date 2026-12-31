#!/usr/bin/env python3
"""Elias-Fano Succinct Monotone Non-Decreasing Sequence Engine with select1/select0 acceleration."""

import argparse
import bisect
import math
import random
import sys
from typing import List, Optional


class EliasFano:
    """Bit-packed Elias-Fano representation for monotone non-decreasing integer sequences."""

    SELECT_SAMPLE = 64

    def __init__(self, seq: List[int]) -> None:
        self.n = len(seq)
        if self.n == 0:
            self.universe = 0
            self.low_bits = 0
            self.low_mask = 0
            self.lower = bytearray()
            self.upper = bytearray()
            self.upper_bits_len = 0
            self.select1_samples: List[int] = []
            self.select0_samples: List[int] = []
            return

        for i in range(1, self.n):
            if seq[i] < seq[i - 1]:
                raise ValueError(f"Sequence must be non-decreasing at index {i}: {seq[i]} < {seq[i-1]}")
        if seq[0] < 0:
            raise ValueError("Sequence values must be non-negative integers")

        self.universe = seq[-1] + 1
        self.low_bits = max(0, int(math.floor(math.log2(max(1, self.universe / self.n)))))
        self.low_mask = (1 << self.low_bits) - 1

        total_low_bits = self.n * self.low_bits
        self.lower = bytearray((total_low_bits + 7) // 8)
        for i, x in enumerate(seq):
            if self.low_bits > 0:
                self._write_lower(i, x & self.low_mask)

        max_high = seq[-1] >> self.low_bits
        self.upper_bits_len = max_high + self.n + 1
        self.upper = bytearray((self.upper_bits_len + 7) // 8)
        self.select1_samples = []
        self.select0_samples = []

        ones = 0
        zeros = 0
        prev_pos = -1
        for i, x in enumerate(seq):
            high = x >> self.low_bits
            pos = high + i
            for zpos in range(prev_pos + 1, pos):
                if zeros % self.SELECT_SAMPLE == 0:
                    self.select0_samples.append(zpos)
                zeros += 1
            self._set_upper_bit(pos)
            if ones % self.SELECT_SAMPLE == 0:
                self.select1_samples.append(pos)
            ones += 1
            prev_pos = pos

    def _write_lower(self, idx: int, val: int) -> None:
        bit_pos = idx * self.low_bits
        for b in range(self.low_bits):
            if (val >> b) & 1:
                p = bit_pos + b
                self.lower[p >> 3] |= 1 << (p & 7)

    def _read_lower(self, idx: int) -> int:
        if self.low_bits == 0:
            return 0
        bit_pos = idx * self.low_bits
        val = 0
        for b in range(self.low_bits):
            p = bit_pos + b
            if (self.lower[p >> 3] >> (p & 7)) & 1:
                val |= 1 << b
        return val

    def _set_upper_bit(self, pos: int) -> None:
        self.upper[pos >> 3] |= 1 << (pos & 7)

    def _get_upper_bit(self, pos: int) -> int:
        if pos < 0 or pos >= self.upper_bits_len:
            return 0
        return (self.upper[pos >> 3] >> (pos & 7)) & 1

    def select1(self, k: int) -> int:
        if k < 0 or k >= self.n:
            raise IndexError(f"select1 index out of range: {k}")
        sample_idx = k // self.SELECT_SAMPLE
        pos = self.select1_samples[sample_idx]
        rem = k - sample_idx * self.SELECT_SAMPLE
        while rem > 0:
            pos += 1
            if self._get_upper_bit(pos):
                rem -= 1
        return pos

    def select0(self, k: int) -> int:
        total_zeros = self.upper_bits_len - self.n
        if k < 0 or k >= total_zeros:
            raise IndexError(f"select0 index out of range: {k} (total_zeros={total_zeros})")
        sample_idx = min(k // self.SELECT_SAMPLE, len(self.select0_samples) - 1)
        pos = self.select0_samples[sample_idx]
        rem = k - sample_idx * self.SELECT_SAMPLE
        while rem > 0 and pos < self.upper_bits_len:
            pos += 1
            if pos < self.upper_bits_len and not self._get_upper_bit(pos):
                rem -= 1
        return pos

    def access(self, i: int) -> int:
        if i < 0 or i >= self.n:
            raise IndexError(f"Index out of range: {i}")
        pos = self.select1(i)
        high = pos - i
        return (high << self.low_bits) | self._read_lower(i)

    def next_geq(self, x: int) -> Optional[int]:
        if self.n == 0:
            return None
        if x <= 0:
            return self.access(0)
        if x >= self.universe:
            return None
        x_high = x >> self.low_bits
        if x_high == 0:
            pos = 0
            idx = 0
        else:
            total_zeros = self.upper_bits_len - self.n
            if x_high - 1 >= total_zeros:
                return None
            zpos = self.select0(x_high - 1)
            pos = zpos + 1
            idx = pos - x_high

        while idx < self.n and pos < self.upper_bits_len:
            if self._get_upper_bit(pos):
                high = pos - idx
                val = (high << self.low_bits) | self._read_lower(idx)
                if val >= x:
                    return val
                idx += 1
            pos += 1
        return None

    def bitvector_bits(self) -> int:
        return (len(self.lower) + len(self.upper)) * 8

    def space_bits(self) -> int:
        index_bits = (len(self.select1_samples) + len(self.select0_samples)) * 32
        return self.bitvector_bits() + index_bits

    def theoretical_bits(self) -> float:
        if self.n == 0:
            return 0.0
        return self.n * (2.0 + math.log2(max(1.0, self.universe / self.n)))


def run_self_test() -> None:
    rng = random.Random(20261231)
    edge_cases = [
        [],
        [0],
        [42],
        [5, 5, 5, 5, 5],
        [0, 1, 2, 3, 4, 5, 6, 7],
        [0, 1000000],
    ]
    for case in edge_cases:
        ef = EliasFano(case)
        for i, v in enumerate(case):
            assert ef.access(i) == v, f"access mismatch on {case} at {i}"
        probes = [-1, 0, 1, 5, 6, 42, 43, 500000, 1000000, 1000001]
        for q in probes:
            pos = bisect.bisect_left(case, q)
            expected = case[pos] if pos < len(case) else None
            got = ef.next_geq(q)
            assert got == expected, f"next_geq({q}) on {case}: got {got}, expected {expected}"

    total_queries = 0
    for _ in range(20):
        n = rng.randint(10, 600)
        u = rng.choice([n, n * 4, n * 64, n * 4096])
        seq = sorted(rng.randint(0, u) for _ in range(n))
        ef = EliasFano(seq)
        for i in range(n):
            assert ef.access(i) == seq[i]
        for _ in range(150):
            q = rng.randint(-5, u + 10)
            pos = bisect.bisect_left(seq, q)
            expected = seq[pos] if pos < n else None
            assert ef.next_geq(q) == expected
            total_queries += 1

    docs = sorted(rng.sample(range(1_000_000), 10_000))
    ef_big = EliasFano(docs)
    bv_bpe = ef_big.bitvector_bits() / len(docs)
    total_bpe = ef_big.space_bits() / len(docs)
    theo_bpe = ef_big.theoretical_bits() / len(docs)
    assert bv_bpe <= theo_bpe + 0.5, f"Bitvector bits/elem {bv_bpe:.2f} exceeded bound {theo_bpe:.2f}"
    try:
        ef_big.select0(ef_big.upper_bits_len)
        raise AssertionError("select0 out-of-range did not raise IndexError")
    except IndexError:
        pass
    print(f"SELF-TEST PASS: edge_cases=6, fuzz_trials=20, next_geq_queries={total_queries}, 10k_docIDs: bitvector={bv_bpe:.2f} bits/elem (theory={theo_bpe:.2f}), total_with_index={total_bpe:.2f} bits/elem (vs 32-bit={32.0/total_bpe:.2f}x smaller)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Elias-Fano succinct monotone sequence engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
