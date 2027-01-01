"""MSB-first Bitstream + Elias Gamma, Elias Delta, and Golomb-Rice universal integer codecs."""

from __future__ import annotations

from typing import List


def _check_int(name: str, val: int) -> None:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{name} must be an integer, not {type(val).__name__}")


class BitWriter:
    def __init__(self) -> None:
        self._buf = bytearray()
        self._cur = 0
        self._nbits = 0
        self.bit_count = 0

    def write_bit(self, bit: int) -> None:
        self._cur = (self._cur << 1) | (1 if bit else 0)
        self._nbits += 1
        self.bit_count += 1
        if self._nbits == 8:
            self._buf.append(self._cur)
            self._cur = 0
            self._nbits = 0

    def write_bits(self, value: int, width: int) -> None:
        _check_int("width", width)
        if width < 0:
            raise ValueError("width must be >= 0")
        for shift in range(width - 1, -1, -1):
            self.write_bit((value >> shift) & 1)

    def to_bytes(self) -> tuple[bytes, int]:
        out = bytearray(self._buf)
        if self._nbits > 0:
            out.append(self._cur << (8 - self._nbits))
        return bytes(out), self.bit_count


class BitReader:
    def __init__(self, data: bytes, total_bits: int | None = None) -> None:
        self._data = data
        self._total_bits = len(data) * 8 if total_bits is None else total_bits
        if self._total_bits < 0 or self._total_bits > len(data) * 8:
            raise ValueError("Invalid total_bits for buffer length")
        self._pos = 0

    @property
    def remaining(self) -> int:
        return self._total_bits - self._pos

    def read_bit(self) -> int:
        if self._pos >= self._total_bits:
            raise EOFError("Truncated bitstream")
        byte = self._data[self._pos >> 3]
        bit = (byte >> (7 - (self._pos & 7))) & 1
        self._pos += 1
        return bit

    def read_bits(self, width: int) -> int:
        _check_int("width", width)
        if width < 0:
            raise ValueError("width must be >= 0")
        val = 0
        for _ in range(width):
            val = (val << 1) | self.read_bit()
        return val


def encode_elias_gamma(values: List[int]) -> tuple[bytes, int]:
    w = BitWriter()
    for n in values:
        _check_int("value", n)
        if n < 1:
            raise ValueError("Elias Gamma requires positive integers >= 1")
        k = n.bit_length() - 1
        w.write_bits(0, k)
        w.write_bits(n, k + 1)
    return w.to_bytes()


def decode_elias_gamma(data: bytes, total_bits: int) -> List[int]:
    r = BitReader(data, total_bits)
    out: List[int] = []
    while r.remaining > 0:
        zeros = 0
        while r.read_bit() == 0:
            zeros += 1
        rem = r.read_bits(zeros) if zeros else 0
        out.append((1 << zeros) | rem)
    return out


def encode_elias_delta(values: List[int]) -> tuple[bytes, int]:
    w = BitWriter()
    for n in values:
        _check_int("value", n)
        if n < 1:
            raise ValueError("Elias Delta requires positive integers >= 1")
        l = n.bit_length()
        ll = l.bit_length() - 1
        w.write_bits(0, ll)
        w.write_bits(l, ll + 1)
        w.write_bits(n & ((1 << (l - 1)) - 1), l - 1)
    return w.to_bytes()


def decode_elias_delta(data: bytes, total_bits: int) -> List[int]:
    r = BitReader(data, total_bits)
    out: List[int] = []
    while r.remaining > 0:
        ll = 0
        while r.read_bit() == 0:
            ll += 1
        l = (1 << ll) | (r.read_bits(ll) if ll else 0)
        rem = r.read_bits(l - 1) if l > 1 else 0
        out.append((1 << (l - 1)) | rem)
    return out


def encode_golomb_rice(values: List[int], k: int) -> tuple[bytes, int]:
    _check_int("k", k)
    if k < 0:
        raise ValueError("Golomb-Rice parameter k must be >= 0")
    w = BitWriter()
    mask = (1 << k) - 1
    for n in values:
        _check_int("value", n)
        if n < 0:
            raise ValueError("Golomb-Rice requires non-negative integers >= 0")
        q = n >> k
        for _ in range(q):
            w.write_bit(1)
        w.write_bit(0)
        if k > 0:
            w.write_bits(n & mask, k)
    return w.to_bytes()


def decode_golomb_rice(data: bytes, total_bits: int, k: int) -> List[int]:
    _check_int("k", k)
    if k < 0:
        raise ValueError("Golomb-Rice parameter k must be >= 0")
    r = BitReader(data, total_bits)
    out: List[int] = []
    while r.remaining > 0:
        q = 0
        while r.read_bit() == 1:
            q += 1
        rem = r.read_bits(k) if k > 0 else 0
        out.append((q << k) | rem)
    return out
