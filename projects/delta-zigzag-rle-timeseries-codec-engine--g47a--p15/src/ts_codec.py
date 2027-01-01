"""Delta-of-Delta + ZigZag + RLE Hybrid Time-Series Integer Codec Engine (P15 V2).

Supports full signed 64-bit input range [INT64_MIN, INT64_MAX] without delta/DoD overflow
via arbitrary-width ZigZag varints, canonical varint checks, and anti-zip-bomb `max_count`.
"""
from __future__ import annotations

import struct
import zlib
from typing import List, Tuple

MAGIC = b"DZR1"
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1
MAX_VARINT_BYTES = 12  # supports up to 84-bit unsigned (covers 66-bit DoD ZigZag cleanly)


def _zigzag_enc_unbounded(v: int) -> int:
    return (v << 1) if v >= 0 else ((-v << 1) - 1)


def _zigzag_dec_unbounded(u: int) -> int:
    return (u >> 1) if (u & 1) == 0 else -((u >> 1) + 1)


def _put_uvarint(buf: bytearray, u: int) -> None:
    while u >= 0x80:
        buf.append((u & 0x7F) | 0x80)
        u >>= 7
    buf.append(u)


def _get_uvarint(data: bytes, pos: int) -> Tuple[int, int]:
    shift = 0
    val = 0
    count = 0
    while True:
        if pos >= len(data):
            raise ValueError("Truncated varint")
        b = data[pos]
        pos += 1
        count += 1
        if count > MAX_VARINT_BYTES:
            raise ValueError("Varint exceeds maximum width")
        if count > 1 and b == 0:
            raise ValueError("Non-canonical overlong varint")
        val |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return val, pos
        shift += 7


def encode_series(values: List[int]) -> bytes:
    n = len(values)
    if n >= (1 << 32):
        raise OverflowError("Series length exceeds uint32 limit")
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError("All series values must be int (not bool)")
        if v < INT64_MIN or v > INT64_MAX:
            raise OverflowError("Value outside signed 64-bit range")

    buf = bytearray(MAGIC)
    buf.extend(struct.pack("<I", n))
    if n == 0:
        buf.extend(struct.pack("<I", zlib.crc32(buf) & 0xFFFFFFFF))
        return bytes(buf)

    _put_uvarint(buf, _zigzag_enc_unbounded(values[0]))
    if n >= 2:
        d0 = values[1] - values[0]
        _put_uvarint(buf, _zigzag_enc_unbounded(d0))
        dods = [(values[i] - values[i - 1]) - (values[i - 1] - values[i - 2]) for i in range(2, n)]
        i, m = 0, len(dods)
        while i < m:
            if dods[i] == 0:
                j = i
                while j < m and dods[j] == 0:
                    j += 1
                buf.append(0x00)
                _put_uvarint(buf, j - i)
                i = j
            else:
                j = i
                while j < m and dods[j] != 0:
                    j += 1
                buf.append(0x01)
                _put_uvarint(buf, j - i)
                for k in range(i, j):
                    _put_uvarint(buf, _zigzag_enc_unbounded(dods[k]))
                i = j

    buf.extend(struct.pack("<I", zlib.crc32(buf) & 0xFFFFFFFF))
    return bytes(buf)


def decode_series(blob: bytes, max_count: int = 10_000_000) -> List[int]:
    if len(blob) < 12 or blob[:4] != MAGIC:
        raise ValueError("Invalid DZR1 header")
    body = blob[:-4]
    expected_crc = struct.unpack("<I", blob[-4:])[0]
    if (zlib.crc32(body) & 0xFFFFFFFF) != expected_crc:
        raise ValueError("CRC32 checksum mismatch")

    n = struct.unpack("<I", body[4:8])[0]
    if n > max_count:
        raise ValueError(f"Declared series count {n} exceeds max_count {max_count}")
    pos = 8
    if n == 0:
        if pos != len(body):
            raise ValueError("Trailing bytes in empty stream")
        return []

    def check_i64(val: int) -> int:
        if val < INT64_MIN or val > INT64_MAX:
            raise ValueError("Decoded value outside signed 64-bit integer range")
        return val

    u0, pos = _get_uvarint(body, pos)
    out = [check_i64(_zigzag_dec_unbounded(u0))]
    if n == 1:
        if pos != len(body):
            raise ValueError("Trailing bytes")
        return out

    ud, pos = _get_uvarint(body, pos)
    prev_delta = _zigzag_dec_unbounded(ud)
    out.append(check_i64(out[0] + prev_delta))

    while len(out) < n:
        if pos >= len(body):
            raise ValueError("Unexpected EOF before count reached")
        tag = body[pos]
        pos += 1
        run_len, pos = _get_uvarint(body, pos)
        if run_len == 0 or len(out) + run_len > n:
            raise ValueError("Invalid RLE run length")
        if tag == 0x00:
            for _ in range(run_len):
                out.append(check_i64(out[-1] + prev_delta))
        elif tag == 0x01:
            for _ in range(run_len):
                udod, pos = _get_uvarint(body, pos)
                prev_delta += _zigzag_dec_unbounded(udod)
                out.append(check_i64(out[-1] + prev_delta))
        else:
            raise ValueError(f"Unknown RLE tag {tag}")

    if pos != len(body):
        raise ValueError("Trailing unconsumed bytes")
    return out
