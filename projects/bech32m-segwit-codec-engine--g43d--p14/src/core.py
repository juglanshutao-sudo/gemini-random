"""Exact BIP-173 (Bech32) & BIP-350 (Bech32m) Polymod Checksum and SegWit Address Codec."""
from __future__ import annotations

from typing import List, Optional, Tuple

CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
CHARSET_MAP = {c: i for i, c in enumerate(CHARSET)}
BECH32_CONST = 1
BECH32M_CONST = 0x2BC830A3
_GEN = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)


def polymod(values: List[int]) -> int:
    chk = 1
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            if (b >> i) & 1:
                chk ^= _GEN[i]
    return chk


def hrp_expand(hrp: str) -> List[int]:
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def create_checksum(hrp: str, data: List[int], spec: str = "bech32m") -> List[int]:
    if spec not in ("bech32", "bech32m"):
        raise ValueError("spec must be 'bech32' or 'bech32m'")
    const = BECH32M_CONST if spec == "bech32m" else BECH32_CONST
    values = hrp_expand(hrp) + data
    pm = polymod(values + [0, 0, 0, 0, 0, 0]) ^ const
    return [(pm >> 5 * (5 - i)) & 31 for i in range(6)]


def bech32_encode(hrp: str, data: List[int], spec: str = "bech32m") -> str:
    if not hrp or any(ord(x) < 33 or ord(x) > 126 for x in hrp) or hrp.lower() != hrp:
        raise ValueError("invalid hrp")
    if spec not in ("bech32", "bech32m"):
        raise ValueError("spec must be 'bech32' or 'bech32m'")
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 or v > 31 for v in data):
        raise ValueError("data must be 5-bit integers")
    combined = data + create_checksum(hrp, data, spec)
    out = hrp + "1" + "".join(CHARSET[d] for d in combined)
    if len(out) > 90:
        raise ValueError("encoded bech32 string exceeds 90-character BIP limit")
    return out


def bech32_decode(bech: str) -> Tuple[str, List[int], str]:
    if not isinstance(bech, str) or len(bech) > 90:
        raise ValueError("invalid bech32 length")
    if any(ord(x) < 33 or ord(x) > 126 for x in bech):
        raise ValueError("non-ASCII character")
    if bech.lower() != bech and bech.upper() != bech:
        raise ValueError("mixed case not allowed")
    bech_l = bech.lower()
    pos = bech_l.rfind("1")
    if pos < 1 or pos + 7 > len(bech_l):
        raise ValueError("invalid separator position")
    hrp = bech_l[:pos]
    data: List[int] = []
    for ch in bech_l[pos + 1 :]:
        if ch not in CHARSET_MAP:
            raise ValueError(f"invalid character {ch!r}")
        data.append(CHARSET_MAP[ch])
    pm = polymod(hrp_expand(hrp) + data)
    if pm == BECH32_CONST:
        spec = "bech32"
    elif pm == BECH32M_CONST:
        spec = "bech32m"
    else:
        raise ValueError("checksum verification failed")
    return hrp, data[:-6], spec


def convertbits(data: List[int], frombits: int, tobits: int, pad: bool = True) -> List[int]:
    acc = 0
    bits = 0
    ret: List[int] = []
    maxv = (1 << tobits) - 1
    max_acc = (1 << (frombits + tobits - 1)) - 1
    for value in data:
        if isinstance(value, bool) or value < 0 or (value >> frombits):
            raise ValueError("invalid input value for convertbits")
        acc = ((acc << frombits) | value) & max_acc
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad:
        if bits:
            ret.append((acc << (tobits - bits)) & maxv)
    elif bits >= frombits or ((acc << (tobits - bits)) & maxv):
        raise ValueError("invalid zero padding")
    return ret


def encode_segwit_address(hrp: str, witver: int, witprog: bytes) -> str:
    if isinstance(witver, bool) or not isinstance(witver, int) or not (0 <= witver <= 16):
        raise ValueError("witness version must be in 0..16")
    if not (2 <= len(witprog) <= 40):
        raise ValueError("witness program length must be 2..40 bytes")
    if witver == 0 and len(witprog) not in (20, 32):
        raise ValueError("SegWit v0 program must be 20 or 32 bytes")
    spec = "bech32" if witver == 0 else "bech32m"
    return bech32_encode(hrp, [witver] + convertbits(list(witprog), 8, 5, pad=True), spec=spec)


def decode_segwit_address(expected_hrp: str, addr: str) -> Tuple[int, bytes]:
    hrp, data, spec = bech32_decode(addr)
    if hrp != expected_hrp.lower() or not data:
        raise ValueError("HRP mismatch or empty data")
    witver = data[0]
    if witver > 16:
        raise ValueError("invalid witness version")
    if (witver == 0 and spec != "bech32") or (witver > 0 and spec != "bech32m"):
        raise ValueError("wrong Bech32/Bech32m checksum constant for witness version")
    prog = bytes(convertbits(data[1:], 5, 8, pad=False))
    if not (2 <= len(prog) <= 40) or (witver == 0 and len(prog) not in (20, 32)):
        raise ValueError("invalid decoded witness program length")
    return witver, prog
