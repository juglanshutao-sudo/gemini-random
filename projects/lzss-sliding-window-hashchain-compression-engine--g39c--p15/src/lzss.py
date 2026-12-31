"""LZSS Sliding-Window Hash-Chain Compression Engine (V2 hardened)."""
from __future__ import annotations
from collections import deque
import struct

MAGIC = b"LZSS"
WINDOW_SIZE = 4096
MIN_MATCH = 3
MAX_MATCH = 18


def compress(data: bytes, max_chain: int = 32) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes")
    if isinstance(max_chain, bool) or not isinstance(max_chain, int) or max_chain < 1:
        raise ValueError("max_chain must be int >= 1")
    n = len(data)
    out = bytearray(MAGIC)
    out += struct.pack("<I", n)
    chains: dict[bytes, deque[int]] = {}
    i = 0
    while i < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len, best_dist = 0, 0
            if i + MIN_MATCH <= n:
                key = bytes(data[i : i + 3])
                if key in chains:
                    for pos in reversed(chains[key]):
                        dist = i - pos
                        if dist > WINDOW_SIZE:
                            break
                        ml = 0
                        limit = min(MAX_MATCH, n - i)
                        while ml < limit and data[pos + ml] == data[i + ml]:
                            ml += 1
                        if ml > best_len:
                            best_len, best_dist = ml, dist
                            if best_len == MAX_MATCH:
                                break
            if best_len >= MIN_MATCH:
                flags |= (1 << bit)
                token = ((best_dist - 1) << 4) | (best_len - MIN_MATCH)
                out += struct.pack("<H", token)
                for k in range(best_len):
                    if i + k + 3 <= n:
                        kk = bytes(data[i + k : i + k + 3])
                        dq = chains.get(kk)
                        if dq is None:
                            dq = deque(maxlen=max_chain)
                            chains[kk] = dq
                        dq.append(i + k)
                i += best_len
            else:
                out.append(data[i])
                if i + 3 <= n:
                    kk = bytes(data[i : i + 3])
                    dq = chains.get(kk)
                    if dq is None:
                        dq = deque(maxlen=max_chain)
                        chains[kk] = dq
                    dq.append(i)
                i += 1
        out[flag_pos] = flags
    return bytes(out)


def decompress(blob: bytes) -> bytes:
    if not isinstance(blob, (bytes, bytearray)) or len(blob) < 8 or blob[:4] != MAGIC:
        raise ValueError("invalid LZSS header")
    orig_len = struct.unpack("<I", blob[4:8])[0]
    out = bytearray()
    p = 8
    n = len(blob)
    while len(out) < orig_len:
        if p >= n:
            raise ValueError("truncated LZSS stream")
        flags = blob[p]
        p += 1
        used_bits = 0
        for bit in range(8):
            if len(out) >= orig_len:
                break
            used_bits = bit + 1
            if (flags >> bit) & 1:
                if p + 2 > n:
                    raise ValueError("truncated LZSS match token")
                token = struct.unpack("<H", blob[p : p + 2])[0]
                p += 2
                dist = (token >> 4) + 1
                length = (token & 0x0F) + MIN_MATCH
                if dist > len(out):
                    raise ValueError("LZSS back-reference out of bounds")
                for _ in range(length):
                    out.append(out[-dist])
            else:
                if p >= n:
                    raise ValueError("truncated LZSS literal")
                out.append(blob[p])
                p += 1
        # Canonical check: unused high flag bits in final block must be 0 (R5 P1 fix)
        if used_bits < 8 and (flags >> used_bits) != 0:
            raise ValueError("non-zero unused LZSS flag bits")
    if len(out) != orig_len or p != n:
        raise ValueError("LZSS length mismatch or trailing garbage")
    return bytes(out)
