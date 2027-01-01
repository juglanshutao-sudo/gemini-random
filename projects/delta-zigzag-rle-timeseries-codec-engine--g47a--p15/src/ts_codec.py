"""Delta-of-Delta + ZigZag + RLE Hybrid Time-Series Integer Codec Engine (P15).

Wire format:
- 4-byte magic b"DZR1"
- uint32 count
- if count > 0: varint zigzag(first_val)
- if count > 1: varint zigzag(first_delta)
- remaining (count - 2) delta-of-delta values encoded as RLE runs:
  - tag byte: 0x00 => zero-run of varint(run_len) consecutive 0s
  - tag byte: 0x01 => literal run of varint(run_len) followed by zigzag varints
- trailing 4-byte CRC32 over header + payload
"""
from __future__ import annotations

import struct
import zlib
from typing import List, Tuple

MAGIC = b"DZR1"
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


def _zigzag_enc(v: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError("Values must be int (not bool)")
    if v < INT64_MIN or v > INT64_MAX:
        raise OverflowError("Value outside signed 64-bit integer range")
    return (v << 1) ^ (v >> 63)


def _zigzag_dec(u: int) -> int:
    return (u >> 1) ^ -(u & 1)


def _put_uvarint(buf: bytearray, u: int) -> None:
    while u >= 0x80:
        buf.append((u & 0x7F) | 0x80)
        u >>= 7
    buf.append(u)


def _get_uvarint(data: bytes, pos: int) -> Tuple[int, int]:
    shift = 0
    val = 0
    while True:
        if pos >= len(data):
            raise ValueError("Truncated varint")
        b = data[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return val, pos
        shift += 7
        if shift > 70:
            raise ValueError("Varint overflow")


def encode_series(values: List[int]) -> bytes:
    buf = bytearray(MAGIC)
    n = len(values)
    buf.extend(struct.pack("<I", n))
    if n == 0:
        crc = zlib.crc32(buf) & 0xFFFFFFFF
        buf.extend(struct.pack("<I", crc))
        return bytes(buf)

    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError("All series values must be int (not bool)")
        if v < INT64_MIN or v > INT64_MAX:
            raise OverflowError("Value outside signed 64-bit range")

    _put_uvarint(buf, _zigzag_enc(values[0]))
    if n >= 2:
        d0 = values[1] - values[0]
        _put_uvarint(buf, _zigzag_enc(d0))
        dods = [(values[i] - values[i - 1]) - (values[i - 1] - values[i - 2]) for i in range(2, n)]
        i = 0
        m = len(dods)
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
                    _put_uvarint(buf, _zigzag_enc(dods[k]))
                i = j

    crc = zlib.crc32(buf) & 0xFFFFFFFF
    buf.extend(struct.pack("<I", crc))
    return bytes(buf)


def decode_series(blob: bytes) -> List[int]:
    if len(blob) < 12 or blob[:4] != MAGIC:
        raise ValueError("Invalid DZR1 header")
    body = blob[:-4]
    expected_crc = struct.unpack("<I", blob[-4:])[0]
    if (zlib.crc32(body) & 0xFFFFFFFF) != expected_crc:
        raise ValueError("CRC32 checksum mismatch")

    n = struct.unpack("<I", body[4:8])[0]
    pos = 8
    if n == 0:
        if pos != len(body):
            raise ValueError("Trailing bytes in empty stream")
        return []

    u0, pos = _get_uvarint(body, pos)
    out = [_zigzag_dec(u0)]
    if n == 1:
        if pos != len(body):
            raise ValueError("Trailing bytes")
        return out

    ud, pos = _get_uvarint(body, pos)
    prev_delta = _zigzag_dec(ud)
    out.append(out[0] + prev_delta)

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
                out.append(out[-1] + prev_delta)
        elif tag == 0x01:
            for _ in range(run_len):
                udod, pos = _get_uvarint(body, pos)
                prev_delta += _zigzag_dec(udod)
                out.append(out[-1] + prev_delta)
        else:
            raise ValueError(f"Unknown RLE tag {tag}")

    if pos != len(body):
        raise ValueError("Trailing unconsumed bytes")
    return out
