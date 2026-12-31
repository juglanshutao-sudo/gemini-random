"""Burrows-Wheeler Transform (BWT) + Move-To-Front (MTF) + Zero-Run RLE Block Engine."""
from __future__ import annotations
import struct
from typing import Tuple


def bwt_encode(data: bytes) -> Tuple[bytes, int]:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes")
    n = len(data)
    if n == 0:
        return b"", 0
    doubled = bytes(data) + bytes(data)
    order = sorted(range(n), key=lambda i: doubled[i : i + n])
    last_col = bytes(doubled[i + n - 1] for i in order)
    primary = order.index(0)
    return last_col, primary


def bwt_decode(last_col: bytes, primary: int) -> bytes:
    if not isinstance(last_col, (bytes, bytearray)):
        raise TypeError("last_col must be bytes")
    n = len(last_col)
    if n == 0:
        if primary != 0:
            raise ValueError("invalid primary index for empty block")
        return b""
    if isinstance(primary, bool) or not isinstance(primary, int) or not (0 <= primary < n):
        raise ValueError("primary index out of range")
    # LF-mapping in O(n) via counting sort
    counts = [0] * 256
    occ = [0] * n
    for i, b in enumerate(last_col):
        occ[i] = counts[b]
        counts[b] += 1
    starts = [0] * 256
    total = 0
    for c in range(256):
        starts[c] = total
        total += counts[c]
    out = bytearray(n)
    idx = primary
    for pos in range(n - 1, -1, -1):
        b = last_col[idx]
        out[pos] = b
        idx = starts[b] + occ[idx]
    return bytes(out)


def mtf_encode(data: bytes) -> bytes:
    alpha = list(range(256))
    out = bytearray()
    for b in data:
        idx = alpha.index(b)
        out.append(idx)
        if idx > 0:
            del alpha[idx]
            alpha.insert(0, b)
    return bytes(out)


def mtf_decode(data: bytes) -> bytes:
    alpha = list(range(256))
    out = bytearray()
    for idx in data:
        b = alpha[idx]
        out.append(b)
        if idx > 0:
            del alpha[idx]
            alpha.insert(0, b)
    return bytes(out)


def rle_zero_encode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        if data[i] == 0:
            run = 0
            while i < n and data[i] == 0 and run < 255:
                run += 1; i += 1
            out.append(0); out.append(run)
        else:
            out.append(data[i]); i += 1
    return bytes(out)


def rle_zero_decode(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        if data[i] == 0:
            if i + 1 >= n or data[i + 1] == 0:
                raise ValueError("corrupted RLE zero run")
            out.extend(bytes(data[i + 1]))
            i += 2
        else:
            out.append(data[i]); i += 1
    return bytes(out)


def compress_block(data: bytes) -> bytes:
    last, primary = bwt_encode(data)
    mtf = mtf_encode(last)
    rle = rle_zero_encode(mtf)
    return b"BWT1" + struct.pack("<I", primary) + rle


def decompress_block(blob: bytes) -> bytes:
    if len(blob) < 8 or blob[:4] != b"BWT1":
        raise ValueError("invalid BWT1 header")
    primary = struct.unpack("<I", blob[4:8])[0]
    mtf = rle_zero_decode(blob[8:])
    last = mtf_decode(mtf)
    return bwt_decode(last, primary)
