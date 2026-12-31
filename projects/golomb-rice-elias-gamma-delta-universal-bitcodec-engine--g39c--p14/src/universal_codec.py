from typing import List, Tuple


def elias_gamma_encode(n: int) -> str:
    if isinstance(n, bool) or n < 1:
        raise ValueError("Elias Gamma requires integer n >= 1")
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b


def elias_gamma_decode(bits: str, pos: int = 0) -> Tuple[int, int]:
    z = 0
    while pos < len(bits) and bits[pos] == "0":
        z += 1
        pos += 1
    if pos + z >= len(bits):
        raise ValueError("Truncated Elias Gamma bitstream")
    val = int(bits[pos : pos + z + 1], 2)
    return val, pos + z + 1


def elias_delta_encode(n: int) -> str:
    if isinstance(n, bool) or n < 1:
        raise ValueError("Elias Delta requires integer n >= 1")
    b = bin(n)[2:]
    return elias_gamma_encode(len(b)) + b[1:]


def elias_delta_decode(bits: str, pos: int = 0) -> Tuple[int, int]:
    length, pos = elias_gamma_decode(bits, pos)
    rem = length - 1
    if pos + rem > len(bits):
        raise ValueError("Truncated Elias Delta bitstream")
    val = (1 << rem) | (int(bits[pos : pos + rem], 2) if rem > 0 else 0)
    return val, pos + rem


def golomb_encode(n: int, m: int) -> str:
    if isinstance(n, bool) or n < 0 or isinstance(m, bool) or m < 1:
        raise ValueError("Golomb requires n >= 0 and m >= 1")
    q, r = divmod(n, m)
    unary = "1" * q + "0"
    if m == 1:
        return unary
    b = (m - 1).bit_length()
    cutoff = (1 << b) - m
    if r < cutoff:
        rem = format(r, f"0{b - 1}b") if b > 1 else ""
    else:
        rem = format(r + cutoff, f"0{b}b")
    return unary + rem


def golomb_decode(bits: str, m: int, pos: int = 0) -> Tuple[int, int]:
    if isinstance(m, bool) or m < 1:
        raise ValueError("Golomb requires m >= 1")
    q = 0
    while pos < len(bits) and bits[pos] == "1":
        q += 1
        pos += 1
    if pos >= len(bits) or bits[pos] != "0":
        raise ValueError("Truncated Golomb unary prefix")
    pos += 1
    if m == 1:
        return q, pos
    b = (m - 1).bit_length()
    cutoff = (1 << b) - m
    if b > 1:
        if pos + b - 1 > len(bits):
            raise ValueError("Truncated Golomb remainder")
        r = int(bits[pos : pos + b - 1], 2)
        pos += b - 1
    else:
        r = 0
    if r >= cutoff:
        if pos >= len(bits):
            raise ValueError("Truncated Golomb extended remainder")
        r = (r << 1) + int(bits[pos]) - cutoff
        pos += 1
    return q * m + r, pos


def rice_encode(n: int, k: int) -> str:
    if isinstance(k, bool) or k < 0:
        raise ValueError("Rice parameter k must be >= 0")
    return golomb_encode(n, 1 << k)


def rice_decode(bits: str, k: int, pos: int = 0) -> Tuple[int, int]:
    if isinstance(k, bool) or k < 0:
        raise ValueError("Rice parameter k must be >= 0")
    return golomb_decode(bits, 1 << k, pos)


def pack_bits(bitstr: str) -> bytes:
    """Pack bitstring into bytes with a 1-byte trailing pad-count header (0..7)."""
    pad = (8 - (len(bitstr) % 8)) % 8
    padded = bitstr + ("0" * pad)
    out = bytearray([pad])
    for i in range(0, len(padded), 8):
        out.append(int(padded[i : i + 8], 2))
    return bytes(out)


def unpack_bits(data: bytes) -> str:
    if not data:
        raise ValueError("Empty packed bitstream")
    pad = data[0]
    if pad > 7:
        raise ValueError("Invalid padding header")
    bits = "".join(format(b, "08b") for b in data[1:])
    if pad > len(bits):
        raise ValueError("Corrupted packed bitstream")
    return bits[:-pad] if pad else bits
