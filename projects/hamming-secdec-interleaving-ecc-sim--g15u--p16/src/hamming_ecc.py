"""Hamming(8,4) SECDED + Block Interleaving Burst-Error Simulator V2 (full bounds validation)."""
from __future__ import annotations
from typing import Dict, List, Tuple


def encode_hamming84(nibble: int) -> int:
    """Encode a 4-bit nibble (0..15) into an 8-bit Hamming(8,4) SECDED codeword."""
    if not isinstance(nibble, int) or not (0 <= nibble <= 15):
        raise ValueError(f"nibble must be an int in 0..15, got {nibble!r}")
    d1 = (nibble >> 3) & 1
    d2 = (nibble >> 2) & 1
    d3 = (nibble >> 1) & 1
    d4 = nibble & 1
    p1 = d1 ^ d2 ^ d4
    p2 = d1 ^ d3 ^ d4
    p3 = d2 ^ d3 ^ d4
    p0 = p1 ^ p2 ^ d1 ^ p3 ^ d2 ^ d3 ^ d4
    bits = [p0, p1, p2, d1, p3, d2, d3, d4]
    val = 0
    for b in bits:
        val = (val << 1) | b
    return val


def decode_hamming84(codeword: int) -> Tuple[int, str]:
    """Decode an 8-bit Hamming(8,4) SECDED codeword.
    Note: Minimum Hamming distance is 4 (corrects any 1-bit error, detects any 2-bit error;
    3-bit errors exceed the distance-4 bound and alias to a 1-bit syndrome).
    """
    if not isinstance(codeword, int) or not (0 <= codeword <= 255):
        raise ValueError(f"codeword must be an int in 0..255, got {codeword!r}")
    bits = [(codeword >> (7 - i)) & 1 for i in range(8)]
    p0, p1, p2, d1, p3, d2, d3, d4 = bits
    s1 = p1 ^ d1 ^ d2 ^ d4
    s2 = p2 ^ d1 ^ d3 ^ d4
    s3 = p3 ^ d2 ^ d3 ^ d4
    syndrome = s1 | (s2 << 1) | (s3 << 2)
    overall = 0
    for b in bits:
        overall ^= b

    if syndrome == 0 and overall == 0:
        status = "ok"
    elif syndrome == 0 and overall == 1:
        bits[0] ^= 1
        status = "corrected_single"
    elif syndrome != 0 and overall == 1:
        bits[syndrome] ^= 1
        status = "corrected_single"
    else:
        status = "double_error_detected"

    nibble = (bits[3] << 3) | (bits[5] << 2) | (bits[6] << 1) | bits[7]
    return nibble, status


def encode_bytes_interleaved(data: bytes, depth: int = 4) -> List[int]:
    if not isinstance(depth, int) or depth < 1:
        raise ValueError(f"depth must be an integer >= 1, got {depth!r}")
    codewords = []
    for byte in data:
        codewords.append(encode_hamming84((byte >> 4) & 0xF))
        codewords.append(encode_hamming84(byte & 0xF))
    while len(codewords) % depth != 0:
        codewords.append(encode_hamming84(0))
    bits = []
    for blk in range(0, len(codewords), depth):
        chunk = codewords[blk:blk + depth]
        for bit_pos in range(7, -1, -1):
            for cw in chunk:
                bits.append((cw >> bit_pos) & 1)
    return bits


def decode_bytes_interleaved(bits: List[int], orig_len: int, depth: int = 4) -> Tuple[bytes, Dict[str, int]]:
    if not isinstance(depth, int) or depth < 1:
        raise ValueError(f"depth must be an integer >= 1, got {depth!r}")
    if len(bits) % (8 * depth) != 0:
        raise ValueError(f"bitstream length {len(bits)} must be a multiple of 8*depth ({8 * depth})")
    needed_cw = orig_len * 2
    codewords = []
    blk_bits = 8 * depth
    for start in range(0, len(bits), blk_bits):
        vals = [0] * depth
        for bit_idx in range(8):
            for j in range(depth):
                vals[j] = (vals[j] << 1) | bits[start + bit_idx * depth + j]
        codewords.extend(vals)
    if len(codewords) < needed_cw:
        raise ValueError(f"bitstream too short for orig_len={orig_len}")

    stats = {"ok": 0, "corrected_single": 0, "double_error_detected": 0}
    nibbles = []
    for cw in codewords[:needed_cw]:
        nib, st = decode_hamming84(cw)
        stats[st] += 1
        nibbles.append(nib)
    out = bytearray()
    for i in range(0, len(nibbles), 2):
        out.append((nibbles[i] << 4) | nibbles[i + 1])
    return bytes(out), stats
