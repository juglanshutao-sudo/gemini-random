"""Lossless Compression Pipelines: LZ77+Huffman, BWT+MTF+RLE0+Huffman, and Adaptive Range/Arithmetic Coding."""
from __future__ import annotations
import heapq
import math
import struct
from collections import Counter


def shannon_entropy_bpb(data: bytes) -> float:
    if not data:
        return 0.0
    n = len(data)
    counts = Counter(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


# --- Canonical Huffman (byte alphabet 0..255) ---
def huffman_compress(data: bytes) -> bytes:
    if not data:
        return b""
    counts = Counter(data)
    if len(counts) == 1:
        sym = next(iter(counts))
        return struct.pack(">BI", 1, len(data)) + bytes([sym])
    heap = [[c, [sym, ""]] for sym, c in counts.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap)
        hi = heapq.heappop(heap)
        for pair in lo[1:]:
            pair[1] = "0" + pair[1]
        for pair in hi[1:]:
            pair[1] = "1" + pair[1]
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    codes = {sym: bits for sym, bits in heap[0][1:]}
    bitstr = "".join(codes[b] for b in data)
    pad = (8 - (len(bitstr) % 8)) % 8
    bitstr += "0" * pad
    payload = bytes(int(bitstr[i:i + 8], 2) for i in range(0, len(bitstr), 8))
    # Header: flag=0, orig_len(4B), pad(1B), num_syms(2B), then (sym, bitlen, code_bytes)
    hdr = bytearray(struct.pack(">BIBH", 0, len(data), pad, len(codes)))
    for sym, bits in sorted(codes.items()):
        blen = len(bits)
        nbytes = (blen + 7) // 8
        hdr.extend(struct.pack(">BB", sym, blen))
        hdr.extend(int(bits, 2).to_bytes(nbytes, "big"))
    return bytes(hdr) + payload


def huffman_decompress(blob: bytes) -> bytes:
    if not blob:
        return b""
    flag = blob[0]
    if flag == 1:
        orig_len = struct.unpack(">I", blob[1:5])[0]
        return bytes([blob[5]]) * orig_len
    orig_len, pad, num_syms = struct.unpack(">IBH", blob[1:8])
    pos = 8
    rev = {}
    for _ in range(num_syms):
        sym, blen = struct.unpack(">BB", blob[pos:pos + 2])
        pos += 2
        nbytes = (blen + 7) // 8
        val = int.from_bytes(blob[pos:pos + nbytes], "big")
        pos += nbytes
        rev[format(val, f"0{blen}b")] = sym
    payload = blob[pos:]
    bits = "".join(f"{b:08b}" for b in payload)
    if pad:
        bits = bits[:-pad]
    out = bytearray()
    cur = ""
    for ch in bits:
        cur += ch
        if cur in rev:
            out.append(rev[cur])
            cur = ""
            if len(out) == orig_len:
                break
    return bytes(out)


# --- Pipeline 1: LZ77 + Huffman ---
def lz77_encode(data: bytes, window: int = 2048, max_match: int = 64) -> bytes:
    out = bytearray()
    n = len(data)
    i = 0
    while i < n:
        start = max(0, i - window)
        best_len = 0
        best_dist = 0
        if i + 3 <= n:
            # Find longest match in sliding window
            sub = data[i:i + 3]
            pos = data.find(sub, start, i)
            while pos != -1:
                mlen = 3
                lim = min(max_match, n - i)
                while mlen < lim and data[pos + mlen] == data[i + mlen]:
                    mlen += 1
                if mlen > best_len:
                    best_len = mlen
                    best_dist = i - pos
                    if best_len == lim:
                        break
                pos = data.find(sub, pos + 1, i)
        if best_len >= 3:
            out.append(1)
            out.extend(struct.pack(">HB", best_dist, best_len))
            i += best_len
        else:
            out.append(0)
            out.append(data[i])
            i += 1
    return bytes(out)


def lz77_decode(stream: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(stream)
    while i < n:
        flag = stream[i]
        i += 1
        if flag == 0:
            out.append(stream[i])
            i += 1
        else:
            dist, mlen = struct.unpack(">HB", stream[i:i + 3])
            i += 3
            for _ in range(mlen):
                out.append(out[-dist])
    return bytes(out)


def compress_lz77_huff(data: bytes, window: int = 2048) -> bytes:
    return huffman_compress(lz77_encode(data, window=window))


def decompress_lz77_huff(blob: bytes) -> bytes:
    return lz77_decode(huffman_decompress(blob))


# --- Pipeline 2: BWT + MTF + Huffman ---
def bwt_encode(data: bytes) -> tuple[bytes, int]:
    if not data:
        return b"", 0
    n = len(data)
    doubled = data + data
    rotations = sorted(range(n), key=lambda idx: doubled[idx:idx + n])
    last_col = bytes(data[(idx - 1) % n] for idx in rotations)
    primary = rotations.index(0)
    return last_col, primary


def bwt_decode(last_col: bytes, primary: int) -> bytes:
    n = len(last_col)
    if n == 0:
        return b""
    counts = [0] * 256
    for b in last_col:
        counts[b] += 1
    starts = [0] * 256
    acc = 0
    for i in range(256):
        starts[i] = acc
        acc += counts[i]
    lf = [0] * n
    seen = [0] * 256
    for i, b in enumerate(last_col):
        lf[i] = starts[b] + seen[b]
        seen[b] += 1
    out = bytearray(n)
    idx = primary
    for i in range(n - 1, -1, -1):
        out[i] = last_col[idx]
        idx = lf[idx]
    return bytes(out)


def mtf_encode(data: bytes) -> bytes:
    table = list(range(256))
    out = bytearray(len(data))
    for i, b in enumerate(data):
        idx = table.index(b)
        out[i] = idx
        if idx:
            table.pop(idx)
            table.insert(0, b)
    return bytes(out)


def mtf_decode(data: bytes) -> bytes:
    table = list(range(256))
    out = bytearray(len(data))
    for i, idx in enumerate(data):
        b = table[idx]
        out[i] = b
        if idx:
            table.pop(idx)
            table.insert(0, b)
    return bytes(out)


def compress_bwt_mtf_huff(data: bytes) -> bytes:
    if not data:
        return b""
    bwt_bytes, primary = bwt_encode(data)
    mtf_bytes = mtf_encode(bwt_bytes)
    comp = huffman_compress(mtf_bytes)
    return struct.pack(">I", primary) + comp


def decompress_bwt_mtf_huff(blob: bytes) -> bytes:
    if not blob:
        return b""
    primary = struct.unpack(">I", blob[:4])[0]
    mtf_bytes = huffman_decompress(blob[4:])
    bwt_bytes = mtf_decode(mtf_bytes)
    return bwt_decode(bwt_bytes, primary)


# --- Pipeline 3: Order-0 Adaptive Arithmetic Coding (32-bit integer range) ---
def compress_adaptive_arith(data: bytes) -> bytes:
    if not data:
        return b""
    TOP = 1 << 24
    HALF = 1 << 23
    QTR = 1 << 22
    MASK = TOP - 1

    freqs = [1] * 256
    total = 256
    lo, hi = 0, MASK
    pending = 0
    bits = []

    def emit(bit: int):
        nonlocal pending
        bits.append(bit)
        while pending > 0:
            bits.append(1 - bit)
            pending -= 1

    for sym in data:
        cum = sum(freqs[:sym])
        rng = hi - lo + 1
        hi = lo + (rng * (cum + freqs[sym])) // total - 1
        lo = lo + (rng * cum) // total
        while True:
            if hi < HALF:
                emit(0)
            elif lo >= HALF:
                emit(1)
                lo -= HALF
                hi -= HALF
            elif lo >= QTR and hi < 3 * QTR:
                pending += 1
                lo -= QTR
                hi -= QTR
            else:
                break
            lo = (lo << 1) & MASK
            hi = ((hi << 1) | 1) & MASK
        freqs[sym] += 1
        total += 1
        if total >= (1 << 14):
            freqs = [(f + 1) >> 1 for f in freqs]
            total = sum(freqs)

    pending += 1
    emit(0 if lo < QTR else 1)
    pad = (8 - (len(bits) % 8)) % 8
    bits.extend([0] * pad)
    payload = bytes(
        sum(bits[i + k] << (7 - k) for k in range(8))
        for i in range(0, len(bits), 8)
    )
    return struct.pack(">I", len(data)) + payload


def decompress_adaptive_arith(blob: bytes) -> bytes:
    if not blob:
        return b""
    orig_len = struct.unpack(">I", blob[:4])[0]
    payload = blob[4:]
    bit_stream = []
    for b in payload:
        for k in range(7, -1, -1):
            bit_stream.append((b >> k) & 1)
    bpos = 0

    def next_bit() -> int:
        nonlocal bpos
        if bpos < len(bit_stream):
            v = bit_stream[bpos]
            bpos += 1
            return v
        return 0

    TOP = 1 << 24
    HALF = 1 << 23
    QTR = 1 << 22
    MASK = TOP - 1

    freqs = [1] * 256
    total = 256
    lo, hi = 0, MASK
    code = 0
    for _ in range(24):
        code = (code << 1) | next_bit()

    out = bytearray()
    for _ in range(orig_len):
        rng = hi - lo + 1
        scaled = ((code - lo + 1) * total - 1) // rng
        cum = 0
        sym = 0
        for s in range(256):
            if cum + freqs[s] > scaled:
                sym = s
                break
            cum += freqs[s]
        out.append(sym)
        hi = lo + (rng * (cum + freqs[sym])) // total - 1
        lo = lo + (rng * cum) // total
        while True:
            if hi < HALF:
                pass
            elif lo >= HALF:
                lo -= HALF
                hi -= HALF
                code -= HALF
            elif lo >= QTR and hi < 3 * QTR:
                lo -= QTR
                hi -= QTR
                code -= QTR
            else:
                break
            lo = (lo << 1) & MASK
            hi = ((hi << 1) | 1) & MASK
            code = ((code << 1) | next_bit()) & MASK
        freqs[sym] += 1
        total += 1
        if total >= (1 << 14):
            freqs = [(f + 1) >> 1 for f in freqs]
            total = sum(freqs)
    return bytes(out)
