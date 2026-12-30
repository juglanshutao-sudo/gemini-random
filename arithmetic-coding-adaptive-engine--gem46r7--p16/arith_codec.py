#!/usr/bin/env python3
"""Pure-Python 32-bit integer-interval adaptive Arithmetic Coding lossless codec (Fenwick Tree O(log A)) & benchmark."""
import argparse
import heapq
import math
import time
from collections import Counter

STATE_BITS = 32
FULL_RANGE = 1 << STATE_BITS
HALF_RANGE = FULL_RANGE >> 1
QUARTER_RANGE = HALF_RANGE >> 1
MASK = FULL_RANGE - 1
EOF_SYM = 256
NUM_SYMS = 257
MAX_TOTAL = 1 << 14

class AdaptiveModel:
    """Order-0 adaptive frequency table backed by a Fenwick Tree (BIT) for O(log A) queries/updates."""
    def __init__(self):
        self.freqs = [1] * NUM_SYMS
        self.bit = [0] * (NUM_SYMS + 1)
        self.total = NUM_SYMS
        for i in range(NUM_SYMS):
            self._bit_add(i + 1, 1)

    def _bit_add(self, idx: int, delta: int):
        n = NUM_SYMS
        while idx <= n:
            self.bit[idx] += delta
            idx += idx & -idx

    def _bit_prefix(self, idx: int) -> int:
        s = 0
        while idx > 0:
            s += self.bit[idx]
            idx -= idx & -idx
        return s

    def _rebuild_bit(self):
        self.bit = [0] * (NUM_SYMS + 1)
        for i, f in enumerate(self.freqs):
            self._bit_add(i + 1, f)

    def get_range(self, sym: int):
        low = self._bit_prefix(sym)
        return low, low + self.freqs[sym], self.total

    def find_symbol(self, scaled: int):
        # Binary lifting on Fenwick tree in O(log NUM_SYMS)
        idx = 0
        acc = 0
        step = 1 << (NUM_SYMS.bit_length() - 1)
        while step > 0:
            nxt = idx + step
            if nxt <= NUM_SYMS and acc + self.bit[nxt] <= scaled:
                acc += self.bit[nxt]
                idx = nxt
            step >>= 1
        sym = idx
        return sym, acc, acc + self.freqs[sym]

    def update(self, sym: int):
        self.freqs[sym] += 1
        self._bit_add(sym + 1, 1)
        self.total += 1
        if self.total >= MAX_TOTAL:
            self.freqs = [(f + 1) >> 1 for f in self.freqs]
            self.total = sum(self.freqs)
            self._rebuild_bit()

def encode_bytes(data: bytes) -> bytes:
    model = AdaptiveModel()
    low, high, pending = 0, MASK, 0
    bits = []

    def emit(bit: int):
        nonlocal pending
        bits.append(bit)
        if pending:
            bits.extend([1 - bit] * pending)
            pending = 0

    for sym in list(data) + [EOF_SYM]:
        rng = high - low + 1
        s_low, s_high, total = model.get_range(sym)
        high = low + (rng * s_high) // total - 1
        low = low + (rng * s_low) // total
        while True:
            if high < HALF_RANGE:
                emit(0)
            elif low >= HALF_RANGE:
                emit(1); low -= HALF_RANGE; high -= HALF_RANGE
            elif low >= QUARTER_RANGE and high < 3 * QUARTER_RANGE:
                pending += 1; low -= QUARTER_RANGE; high -= QUARTER_RANGE
            else:
                break
            low = (low << 1) & MASK
            high = ((high << 1) | 1) & MASK
        model.update(sym)

    pending += 1
    emit(0 if low < QUARTER_RANGE else 1)

    out = bytearray()
    cur, cnt = 0, 0
    for b in bits:
        cur = (cur << 1) | b
        cnt += 1
        if cnt == 8:
            out.append(cur); cur = 0; cnt = 0
    if cnt:
        out.append(cur << (8 - cnt))
    return bytes(out)

def decode_bytes(payload: bytes) -> bytes:
    model = AdaptiveModel()
    bit_idx, total_bits = 0, len(payload) * 8

    def read_bit() -> int:
        nonlocal bit_idx
        if bit_idx >= total_bits:
            return 0
        b = (payload[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1
        bit_idx += 1
        return b

    low, high, code = 0, MASK, 0
    for _ in range(STATE_BITS):
        code = (code << 1) | read_bit()

    out = bytearray()
    while True:
        rng = high - low + 1
        scaled = ((code - low + 1) * model.total - 1) // rng
        sym, s_low, s_high = model.find_symbol(scaled)
        if sym == EOF_SYM:
            break
        out.append(sym)
        high = low + (rng * s_high) // model.total - 1
        low = low + (rng * s_low) // model.total
        while True:
            if high < HALF_RANGE:
                pass
            elif low >= HALF_RANGE:
                code -= HALF_RANGE; low -= HALF_RANGE; high -= HALF_RANGE
            elif low >= QUARTER_RANGE and high < 3 * QUARTER_RANGE:
                code -= QUARTER_RANGE; low -= QUARTER_RANGE; high -= QUARTER_RANGE
            else:
                break
            low = (low << 1) & MASK
            high = ((high << 1) | 1) & MASK
            code = ((code << 1) | read_bit()) & MASK
        model.update(sym)
    return bytes(out)

def shannon_entropy_bytes(data: bytes) -> float:
    if not data:
        return 0.0
    n = len(data)
    c = Counter(data)
    return -sum(v * math.log2(v / n) for v in c.values()) / 8.0

def static_huffman_bits(data: bytes) -> int:
    if not data:
        return 0
    c = Counter(data)
    if len(c) == 1:
        return len(data)
    heap = [[f, [sym, 0]] for sym, f in c.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo, hi = heapq.heappop(heap), heapq.heappop(heap)
        for pair in lo[1:]: pair[1] += 1
        for pair in hi[1:]: pair[1] += 1
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    lengths = {sym: ln for sym, ln in heap[0][1:]}
    return sum(c[sym] * lengths[sym] for sym in c)

def self_test():
    cases = [
        ("empty", b""),
        ("single", b"A"),
        ("skewed_95pct", b"A" * 1900 + b"BCDE" * 25),
        ("text_repeat", b"the quick brown fox jumps over the lazy dog. " * 40),
        ("binary_all", bytes(range(256)) * 4),
    ]
    for name, raw in cases:
        t0 = time.perf_counter()
        enc = encode_bytes(raw)
        dec = decode_bytes(enc)
        ms = (time.perf_counter() - t0) * 1000
        assert dec == raw, f"Round-trip mismatch on {name}"
        ent = shannon_entropy_bytes(raw)
        huff = static_huffman_bits(raw) / 8.0
        print(f"[{name}] raw={len(raw)}B | arith={len(enc)}B | huffman_payload={huff:.1f}B | entropy={ent:.1f}B | {ms:.1f}ms")
    skew_raw = (b"A" * 19 + b"B") * 300
    skew_enc = encode_bytes(skew_raw)
    assert decode_bytes(skew_enc) == skew_raw
    assert len(skew_enc) < len(skew_raw) / 8.0 * 0.55
    print(f"Skewed 95/5 proof (Fenwick BIT): raw={len(skew_raw)}B -> arith={len(skew_enc)}B ({len(skew_enc)*8/len(skew_raw):.3f} bits/sym vs Huffman >=750B). PASS!")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", choices=["encode", "decode"])
    ap.add_argument("infile", nargs="?")
    ap.add_argument("outfile", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.mode:
        self_test(); return
    with open(args.infile, "rb") as fi:
        data = fi.read()
    out = encode_bytes(data) if args.mode == "encode" else decode_bytes(data)
    with open(args.outfile, "wb") as fo:
        fo.write(out)

if __name__ == "__main__":
    main()
