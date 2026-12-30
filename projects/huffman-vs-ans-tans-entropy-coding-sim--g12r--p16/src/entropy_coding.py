"""Entropy Coding Engine: Canonical Huffman vs rANS (Range Asymmetric Numeral Systems) vs Shannon Bound."""
from collections import Counter
import heapq
import math


def shannon_entropy_bits(data: bytes) -> float:
    if not data:
        return 0.0
    n = len(data)
    counts = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def huffman_encode(data: bytes):
    if not data:
        return b"", {}, 0
    counts = Counter(data)
    if len(counts) == 1:
        sym = next(iter(counts))
        return bytes((len(data) + 7) // 8), {sym: "0"}, len(data)
    heap = [[w, [sym, ""]] for sym, w in counts.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap)
        hi = heapq.heappop(heap)
        for pair in lo[1:]:
            pair[1] = "0" + pair[1]
        for pair in hi[1:]:
            pair[1] = "1" + pair[1]
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    codes = {sym: code for sym, code in heap[0][1:]}
    bitstr = "".join(codes[b] for b in data)
    nbits = len(bitstr)
    pad = (8 - (nbits % 8)) % 8
    bitstr_p = bitstr + ("0" * pad)
    out = bytes(int(bitstr_p[i : i + 8], 2) for i in range(0, len(bitstr_p), 8))
    return out, codes, nbits


def huffman_decode(payload: bytes, codes: dict, nbits: int) -> bytes:
    if nbits == 0:
        return b""
    inv = {v: k for k, v in codes.items()}
    bits = "".join(f"{b:08b}" for b in payload)[:nbits]
    out = bytearray()
    buf = ""
    for ch in bits:
        buf += ch
        if buf in inv:
            out.append(inv[buf])
            buf = ""
    if buf:
        raise ValueError("Corrupted Huffman bitstream")
    return bytes(out)


def _normalize_freqs(counts: Counter, scale_bits: int = 12):
    M = 1 << scale_bits
    total = sum(counts.values())
    syms = sorted(counts.keys())
    freqs = {}
    for s in syms:
        freqs[s] = max(1, int(round(counts[s] * M / total)))
    diff = M - sum(freqs.values())
    # Adjust largest-count symbol
    top = max(syms, key=lambda s: freqs[s])
    freqs[top] += diff
    if freqs[top] < 1:
        raise ValueError("Cannot normalize frequencies into scale_bits")
    cum = {}
    acc = 0
    for s in syms:
        cum[s] = acc
        acc += freqs[s]
    return freqs, cum, M


def rans_encode(data: bytes, scale_bits: int = 12):
    """Streaming 32-bit rANS encoder (Duda 2013) with 16-bit renormalization."""
    if not data:
        return 0, [], {}, {}, 0
    counts = Counter(data)
    freqs, cum, M = _normalize_freqs(counts, scale_bits)
    RANS_L = 1 << 16
    x = RANS_L
    out_words = []
    # rANS encodes in reverse order for LIFO decoding
    for s in reversed(data):
        f = freqs[s]
        c = cum[s]
        x_max = ((RANS_L >> scale_bits) << 16) * f
        while x >= x_max:
            out_words.append(x & 0xFFFF)
            x >>= 16
        x = ((x // f) << scale_bits) + (x % f) + c
    return x, out_words, freqs, cum, len(data)


def rans_decode(state: int, out_words: list[int], freqs: dict, cum: dict, length: int, scale_bits: int = 12) -> bytes:
    if length == 0:
        return b""
    M = 1 << scale_bits
    mask = M - 1
    RANS_L = 1 << 16
    # Slot lookup table
    slot_to_sym = [0] * M
    for s, f in freqs.items():
        c = cum[s]
        for i in range(c, c + f):
            slot_to_sym[i] = s

    words = list(out_words)
    x = state
    out = bytearray()
    for _ in range(length):
        slot = x & mask
        s = slot_to_sym[slot]
        x = freqs[s] * (x >> scale_bits) + slot - cum[s]
        while x < RANS_L and words:
            x = (x << 16) | words.pop()
        out.append(s)
    return bytes(out)


if __name__ == "__main__":
    # Highly skewed binary-like distribution (p=0.92, 0.08) where Huffman wastes ~0.6 bits/sym vs rANS!
    data = bytes([65] * 9200 + [66] * 800)
    H = shannon_entropy_bits(data)
    h_bytes, h_codes, h_bits = huffman_encode(data)
    x, words, freqs, cum, n = rans_encode(data)
    rans_bits = len(words) * 16 + 32
    assert huffman_decode(h_bytes, h_codes, h_bits) == data
    assert rans_decode(x, words, freqs, cum, n) == data
    print(f"Skewed (92/8): Shannon H={H:.4f} b/sym | Huffman={h_bits/len(data):.4f} b/sym | rANS={rans_bits/len(data):.4f} b/sym")
