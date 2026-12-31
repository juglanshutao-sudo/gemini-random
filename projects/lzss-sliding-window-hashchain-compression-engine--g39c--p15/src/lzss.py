import struct
from collections import deque

MIN_MATCH = 3
MAX_MATCH = 18
WINDOW_SIZE = 4096
MAGIC = b"LZSS"


def compress(data: bytes, max_chain: int = 32) -> bytes:
    """Compress bytes using LZSS (8-item flag byte, 12-bit offset, 4-bit length)."""
    n = len(data)
    out = bytearray(MAGIC)
    out.extend(struct.pack("<I", n))
    buckets: dict[bytes, deque] = {}
    i = 0
    while i < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len = 0
            best_dist = 0
            if i + MIN_MATCH <= n:
                key = data[i : i + MIN_MATCH]
                cand_q = buckets.get(key)
                if cand_q:
                    checked = 0
                    for pos in reversed(cand_q):
                        dist = i - pos
                        if dist > WINDOW_SIZE or checked >= max_chain:
                            break
                        checked += 1
                        mlen = 0
                        max_l = min(MAX_MATCH, n - i)
                        while mlen < max_l and data[pos + mlen] == data[i + mlen]:
                            mlen += 1
                        if mlen >= MIN_MATCH and mlen > best_len:
                            best_len = mlen
                            best_dist = dist
                            if best_len == MAX_MATCH:
                                break
            if best_len >= MIN_MATCH:
                flags |= (1 << bit)
                token = ((best_dist - 1) << 4) | (best_len - MIN_MATCH)
                out.extend(struct.pack("<H", token))
                for step in range(best_len):
                    if i + step + MIN_MATCH <= n:
                        k = data[i + step : i + step + MIN_MATCH]
                        q = buckets.setdefault(k, deque(maxlen=max_chain))
                        q.append(i + step)
                i += best_len
            else:
                out.append(data[i])
                if i + MIN_MATCH <= n:
                    k = data[i : i + MIN_MATCH]
                    q = buckets.setdefault(k, deque(maxlen=max_chain))
                    q.append(i)
                i += 1
        out[flag_pos] = flags
    return bytes(out)


def decompress(blob: bytes, max_output_bytes: int = 32 * 1024 * 1024) -> bytes:
    """Decompress LZSS stream with strict header, bounds, and overlap-safe copy."""
    if len(blob) < 8 or blob[:4] != MAGIC:
        raise ValueError("Invalid LZSS magic header")
    expected_len = struct.unpack("<I", blob[4:8])[0]
    if expected_len > max_output_bytes:
        raise ValueError("Declared LZSS output exceeds max_output_bytes limit")
    out = bytearray()
    pos = 8
    n = len(blob)
    while len(out) < expected_len:
        if pos >= n:
            raise ValueError("Truncated LZSS flag byte")
        flags = blob[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= expected_len:
                break
            if (flags >> bit) & 1:
                if pos + 2 > n:
                    raise ValueError("Truncated LZSS match token")
                token = struct.unpack("<H", blob[pos : pos + 2])[0]
                pos += 2
                dist = (token >> 4) + 1
                mlen = (token & 0x0F) + MIN_MATCH
                if dist > len(out):
                    raise ValueError("LZSS back-reference exceeds decoded output")
                if len(out) + mlen > expected_len:
                    raise ValueError("LZSS match overflows declared output length")
                for _ in range(mlen):
                    out.append(out[-dist])
            else:
                if pos >= n:
                    raise ValueError("Truncated LZSS literal byte")
                out.append(blob[pos])
                pos += 1
    if pos != n:
        raise ValueError("Trailing bytes after LZSS stream")
    return bytes(out)
