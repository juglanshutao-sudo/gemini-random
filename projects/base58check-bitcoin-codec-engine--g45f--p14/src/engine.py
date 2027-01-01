"""Zero-dependency Bitcoin Base58 & Base58Check (double-SHA256) codec engine."""

from __future__ import annotations

import hashlib

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
ALPHABET_MAP = {ch: idx for idx, ch in enumerate(ALPHABET)}


def b58encode(data: bytes) -> str:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    if not data:
        return ""
    leading_zeros = 0
    for b in data:
        if b == 0:
            leading_zeros += 1
        else:
            break
    num = int.from_bytes(data, "big")
    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, 58)
        chars.append(ALPHABET[rem])
    return ("1" * leading_zeros) + "".join(reversed(chars))


def b58decode(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    if not text:
        return b""
    leading_ones = 0
    for ch in text:
        if ch == "1":
            leading_ones += 1
        else:
            break
    num = 0
    for ch in text:
        if ch not in ALPHABET_MAP:
            raise ValueError(f"Invalid Base58 character: {ch!r}")
        num = num * 58 + ALPHABET_MAP[ch]
    raw = b"" if num == 0 else num.to_bytes((num.bit_length() + 7) // 8, "big")
    return (b"\x00" * leading_ones) + raw


def _checksum4(payload: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]


def b58check_encode(version: int, payload: bytes) -> str:
    if isinstance(version, bool) or not isinstance(version, int):
        raise TypeError("version must be an integer")
    if not (0 <= version <= 255):
        raise ValueError("version byte must be in 0..255")
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes or bytearray")
    body = bytes([version]) + bytes(payload)
    return b58encode(body + _checksum4(body))


def b58check_decode(text: str) -> tuple[int, bytes]:
    raw = b58decode(text)
    if len(raw) < 5:
        raise ValueError("Base58Check payload too short")
    body, csum = raw[:-4], raw[-4:]
    if _checksum4(body) != csum:
        raise ValueError("Invalid Base58Check checksum")
    return body[0], body[1:]
