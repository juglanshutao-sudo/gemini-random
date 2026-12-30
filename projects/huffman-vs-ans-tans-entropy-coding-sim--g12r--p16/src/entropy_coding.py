"""Canonical Huffman vs rANS vs tANS (Tabled ANS) Entropy Coding Simulator (V2 complete)."""
from __future__ import annotations

import heapq
import math
from collections import Counter


def shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    n = len(data)
    counts = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


# ---------------------------------------------------------------------------
# 1. True Canonical Huffman (sorted by (length, symbol) + trie decoding)
# ---------------------------------------------------------------------------
def build_canonical_huffman_codes(data: bytes) -> dict[int, str]:
    counts = Counter(data)
    if len(counts) == 1:
        sym = next(iter(counts))
        return {sym: "0"}
    heap = [[w, [sym, 0]] for sym, w in sorted(counts.items())]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap)
        hi = heapq.heappop(heap)
        for pair in lo[1:]:
            pair[1] += 1
        for pair in hi[1:]:
            pair[1] += 1
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    lengths = sorted(((length, sym) for sym, length in heap[0][1:]))
    codes: dict[int, str] = {}
    code_val = 0
    prev_len = lengths[0][0]
    for length, sym in lengths:
        code_val <<= (length - prev_len)
        codes[sym] = format(code_val, f"0{length}b")
        code_val += 1
        prev_len = length
    return codes


def huffman_encode(data: bytes) -> tuple[str, dict[int, str]]:
    if not data:
        return "", {}
    codes = build_canonical_huffman_codes(data)
    return "".join(codes[b] for b in data), codes


def huffman_decode(bitstr: str, codes: dict[int, str]) -> bytes:
    if not bitstr:
        return b""
    # Build binary trie for O(N) decoding
    root: dict = {}
    for sym, code in codes.items():
        node = root
        for ch in code:
            node = node.setdefault(ch, {})
        node["sym"] = sym
    out = bytearray()
    node = root
    for ch in bitstr:
        node = node[ch]
        if "sym" in node:
            out.append(node["sym"])
            node = root
    return bytes(out)


# ---------------------------------------------------------------------------
# 2. Shared Frequency Normalization (with strict scale_bits validation)
# ---------------------------------------------------------------------------
def _normalize_freqs(counts: Counter, scale_bits: int) -> tuple[dict[int, int], dict[int, int]]:
    if not (1 <= scale_bits <= 15):
        raise ValueError("scale_bits must be in [1, 15]")
    M = 1 << scale_bits
    if len(counts) > M:
        raise ValueError(f"Alphabet size {len(counts)} exceeds M=2^{scale_bits}={M}")
    total = sum(counts.values())
    freqs = {s: max(1, int(round(c * M / total))) for s, c in counts.items()}
    diff = M - sum(freqs.values())
    syms = sorted(freqs.keys(), key=lambda s: freqs[s], reverse=True)
    i = 0
    while diff != 0:
        s = syms[i % len(syms)]
        if diff > 0:
            freqs[s] += 1
            diff -= 1
        elif freqs[s] > 1:
            freqs[s] -= 1
            diff += 1
        i += 1
    cum: dict[int, int] = {}
    acc = 0
    for s in sorted(freqs):
        cum[s] = acc
        acc += freqs[s]
    return freqs, cum


# ---------------------------------------------------------------------------
# 3. rANS (Range Asymmetric Numeral Systems)
# ---------------------------------------------------------------------------
RANS_L = 1 << 16


def rans_encode(data: bytes, scale_bits: int = 12) -> tuple[int, list[int], dict[int, int], dict[int, int]]:
    if not data:
        return RANS_L, [], {}, {}
    freqs, cum = _normalize_freqs(Counter(data), scale_bits)
    x = RANS_L
    out_words: list[int] = []
    for sym in reversed(data):
        f = freqs[sym]
        c = cum[sym]
        x_max = ((RANS_L >> scale_bits) << 16) * f
        while x >= x_max:
            out_words.append(x & 0xFFFF)
            x >>= 16
        x = ((x // f) << scale_bits) + (x % f) + c
    return x, out_words, freqs, cum


def rans_decode(state: int, words: list[int], n: int, freqs: dict[int, int], cum: dict[int, int], scale_bits: int = 12) -> bytes:
    if n == 0:
        return b""
    M = 1 << scale_bits
    mask = M - 1
    slot_to_sym = [0] * M
    for s, f in freqs.items():
        c = cum[s]
        for k in range(c, c + f):
            slot_to_sym[k] = s
    x = state
    w = list(words)
    out = bytearray()
    for _ in range(n):
        slot = x & mask
        sym = slot_to_sym[slot]
        out.append(sym)
        x = freqs[sym] * (x >> scale_bits) + slot - cum[sym]
        while x < RANS_L and w:
            x = (x << 16) | w.pop()
    return bytes(out)


# ---------------------------------------------------------------------------
# 4. tANS (Tabled Asymmetric Numeral Systems / FSE-style finite-state machine)
# ---------------------------------------------------------------------------
def tans_build_table(freqs: dict[int, int], table_log: int) -> dict:
    """Build tANS encoding & decoding tables for state range [L, 2L)."""
    L = 1 << table_log
    # Spread symbols across L slots using prime-step stride (5/8 L + 3)
    step = (L >> 1) + (L >> 3) + 3
    mask = L - 1
    pos = 0
    spread = [0] * L
    for sym in sorted(freqs):
        for _ in range(freqs[sym]):
            spread[pos] = sym
            pos = (pos + step) & mask

    # Decode table: for each state X in [L, 2L), map to (sym, nb_bits, new_state_base)
    next_occ = dict(freqs)
    dec_sym = [0] * L
    dec_nb = [0] * L
    dec_base = [0] * L

    # Encode table: for each sym, list of target states indexed by y in [freqs[s], 2*freqs[s])
    enc_table: dict[int, dict[int, int]] = {s: {} for s in freqs}
    for slot in range(L):
        s = spread[slot]
        x = next_occ[s]
        next_occ[s] += 1
        nb = table_log - (x.bit_length() - 1)
        dec_sym[slot] = s
        dec_nb[slot] = nb
        dec_base[slot] = (x << nb) - L
        enc_table[s][x] = L + slot

    # Precompute per-symbol renormalization thresholds
    enc_meta: dict[int, tuple[int, int, int]] = {}
    for s, f in freqs.items():
        k_max = table_log - (f.bit_length() - 1)
        max_state = (2 * f) << k_max
        enc_meta[s] = (f, k_max, max_state)

    return {
        "L": L,
        "table_log": table_log,
        "dec_sym": dec_sym,
        "dec_nb": dec_nb,
        "dec_base": dec_base,
        "enc_table": enc_table,
        "enc_meta": enc_meta,
    }


def tans_encode(data: bytes, table_log: int = 10) -> tuple[int, list[int], dict]:
    if not data:
        return 1 << table_log, [], {}
    freqs, _ = _normalize_freqs(Counter(data), table_log)
    tbl = tans_build_table(freqs, table_log)
    L = tbl["L"]
    state = L
    bits: list[int] = []
    for sym in reversed(data):
        f, _, _ = tbl["enc_meta"][sym]
        # Renormalize state down into [f, 2f)
        while state >= 2 * f:
            bits.append(state & 1)
            state >>= 1
        state = tbl["enc_table"][sym][state]
    return state, bits, tbl


def tans_decode(state: int, bits: list[int], n: int, tbl: dict) -> bytes:
    if n == 0:
        return b""
    L = tbl["L"]
    b = list(bits)
    out = bytearray()
    for _ in range(n):
        slot = state - L
        out.append(tbl["dec_sym"][slot])
        nb = tbl["dec_nb"][slot]
        val = 0
        for _ in range(nb):
            val = (val << 1) | (b.pop() if b else 0)
        state = L + tbl["dec_base"][slot] + val
    return bytes(out)


def benchmark_coders(data: bytes) -> dict:
    h = shannon_entropy(data)
    h_bits, codes = huffman_encode(data)
    assert huffman_decode(h_bits, codes) == data

    st_r, words_r, freqs_r, cum_r = rans_encode(data, scale_bits=12)
    assert rans_decode(st_r, words_r, len(data), freqs_r, cum_r, scale_bits=12) == data

    st_t, bits_t, tbl_t = tans_encode(data, table_log=10)
    assert tans_decode(st_t, bits_t, len(data), tbl_t) == data

    n = len(data)
    return {
        "shannon_bps": h,
        "huffman_bps": len(h_bits) / n,
        "rans_bps": (len(words_r) * 16 + 32) / n,
        "tans_bps": (len(bits_t) + 10) / n,
    }
