"""From-scratch Hamming(7,4), Extended Hamming(8,4) SEC-DED, and Block Interleaving burst ECC."""

from typing import List, Tuple


def encode_hamming84(nibble: int) -> int:
    """Encode 4-bit nibble (d3 d2 d1 d0) into 8-bit Extended Hamming(8,4) SEC-DED codeword.
    Bit positions 1..7 are standard Hamming(7,4), bit 0 is overall even parity.
    """
    d0 = (nibble >> 0) & 1
    d1 = (nibble >> 1) & 1
    d2 = (nibble >> 2) & 1
    d3 = (nibble >> 3) & 1
    p1 = d0 ^ d1 ^ d3
    p2 = d0 ^ d2 ^ d3
    p4 = d1 ^ d2 ^ d3
    # Positions 1..7: p1, p2, d0, p4, d1, d2, d3
    bits7 = (p1 << 1) | (p2 << 2) | (d0 << 3) | (p4 << 4) | (d1 << 5) | (d2 << 6) | (d3 << 7)
    p0 = bin(bits7).count("1") & 1
    return bits7 | p0


def decode_hamming84(codeword: int) -> Tuple[int, str]:
    """Decode 8-bit SEC-DED codeword. Returns (nibble, status) where status in
    {'clean', 'corrected_single', 'detected_double'}.
    """
    b = [(codeword >> i) & 1 for i in range(8)]
    s1 = b[1] ^ b[3] ^ b[5] ^ b[7]
    s2 = b[2] ^ b[3] ^ b[6] ^ b[7]
    s4 = b[4] ^ b[5] ^ b[6] ^ b[7]
    syndrome = s1 | (s2 << 1) | (s4 << 2)
    overall_parity = sum(b) & 1

    if syndrome == 0 and overall_parity == 0:
        status = "clean"
    elif syndrome != 0 and overall_parity == 1:
        b[syndrome] ^= 1
        status = "corrected_single"
    elif syndrome == 0 and overall_parity == 1:
        b[0] ^= 1
        status = "corrected_single"
    else:
        status = "detected_double"

    nibble = b[3] | (b[5] << 1) | (b[6] << 2) | (b[7] << 3)
    return nibble, status


def encode_bytes_interleaved(data: bytes, depth: int = 4) -> List[int]:
    """Encode bytes into 8-bit SEC-DED codewords and bit-interleave across `depth` codewords."""
    codewords = []
    for byte in data:
        codewords.append(encode_hamming84(byte & 0x0F))
        codewords.append(encode_hamming84((byte >> 4) & 0x0F))
    while len(codewords) % depth != 0:
        codewords.append(encode_hamming84(0))

    bits_out: List[int] = []
    for blk in range(0, len(codewords), depth):
        group = codewords[blk : blk + depth]
        for bit_pos in range(8):
            for cw in group:
                bits_out.append((cw >> bit_pos) & 1)
    return bits_out


def decode_bytes_interleaved(bits: List[int], orig_len: int, depth: int = 4) -> Tuple[bytes, int, int]:
    """De-interleave bits and SEC-DED decode. Returns (bytes, single_corrected, double_detected)."""
    cw_list: List[int] = []
    blk_bits = 8 * depth
    for start in range(0, len(bits), blk_bits):
        group = [0] * depth
        for bit_pos in range(8):
            for g in range(depth):
                b = bits[start + bit_pos * depth + g]
                group[g] |= b << bit_pos
        cw_list.extend(group)

    out = bytearray()
    single_corr = 0
    double_det = 0
    for i in range(0, orig_len * 2, 2):
        lo, s1 = decode_hamming84(cw_list[i])
        hi, s2 = decode_hamming84(cw_list[i + 1])
        for st in (s1, s2):
            if st == "corrected_single":
                single_corr += 1
            elif st == "detected_double":
                double_det += 1
        out.append((hi << 4) | lo)
    return bytes(out), single_corr, double_det
