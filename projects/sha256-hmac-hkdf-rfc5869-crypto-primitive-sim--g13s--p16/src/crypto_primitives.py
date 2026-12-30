#!/usr/bin/env python3
"""From-scratch Pure-Python SHA-256 (FIPS 180-4), HMAC-SHA256 (RFC 2104), HKDF-SHA256 (RFC 5869) + Round Tracer & Avalanche CLI (V2)."""
import argparse
import json
import struct
from typing import Dict, List, Tuple

_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]

_H0 = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
]


def _rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def _sha256_core(data: bytes, record_trace: bool = False):
    bit_len = len(data) * 8
    padded = bytearray(data)
    padded.append(0x80)
    while (len(padded) % 64) != 56:
        padded.append(0x00)
    padded.extend(struct.pack(">Q", bit_len))

    h = list(_H0)
    trace: List[Dict[str, str | int]] = []
    for blk_idx, off in enumerate(range(0, len(padded), 64)):
        w = list(struct.unpack(">16I", padded[off:off + 64]))
        for i in range(16, 64):
            s0 = _rotr(w[i - 15], 7) ^ _rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = _rotr(w[i - 2], 17) ^ _rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w.append((w[i - 16] + s0 + w[i - 7] + s1) & 0xFFFFFFFF)
        a, b, c, d, e, f, g, hh = h
        for i in range(64):
            S1 = _rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)
            ch = (e & f) ^ ((~e) & g)
            t1 = (hh + S1 + ch + _K[i] + w[i]) & 0xFFFFFFFF
            S0 = _rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (S0 + maj) & 0xFFFFFFFF
            hh, g, f, e = g, f, e, (d + t1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (t1 + t2) & 0xFFFFFFFF
            if record_trace and blk_idx == 0:
                trace.append({"round": i, "a": f"{a:08x}", "e": f"{e:08x}", "t1": f"{t1:08x}", "t2": f"{t2:08x}"})
        h = [(x + y) & 0xFFFFFFFF for x, y in zip(h, (a, b, c, d, e, f, g, hh))]
    digest = struct.pack(">8I", *h)
    return (digest, trace) if record_trace else digest


def sha256(data: bytes) -> bytes:
    return _sha256_core(data, record_trace=False)


def sha256_trace(data: bytes) -> Tuple[bytes, List[Dict[str, str | int]]]:
    return _sha256_core(data, record_trace=True)


def hmac_sha256(key: bytes, msg: bytes) -> bytes:
    block_size = 64
    if len(key) > block_size:
        key = sha256(key)
    key = key.ljust(block_size, bytes([0]))
    o_key_pad = bytes(b ^ 0x5C for b in key)
    i_key_pad = bytes(b ^ 0x36 for b in key)
    return sha256(o_key_pad + sha256(i_key_pad + msg))


def hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    if not salt:
        salt = bytes(32)
    return hmac_sha256(salt, ikm)


def hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    if length < 0 or length > 255 * 32:
        raise ValueError("HKDF-SHA256 output length must be in [0, 8160]")
    n = (length + 31) // 32
    okm = bytearray()
    t = b""
    for i in range(1, n + 1):
        t = hmac_sha256(prk, t + info + bytes([i]))
        okm.extend(t)
    return bytes(okm[:length])


def hkdf_sha256(ikm: bytes, length: int, salt: bytes = b"", info: bytes = b"") -> bytes:
    return hkdf_expand(hkdf_extract(salt, ikm), info, length)


def constant_time_compare(a: bytes, b: bytes) -> bool:
    """Constant-time byte comparison for fixed-length digests/tags (returns False immediately on length mismatch)."""
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= x ^ y
    return diff == 0


def avalanche_report(data: bytes) -> Dict[str, float]:
    """Flip each bit in data (up to first 64 bits) and measure SHA-256 Hamming distance vs ideal 128 bits."""
    if not data:
        data = b"gemini-random"
    base = sha256(data)
    dists = []
    max_bits = min(len(data) * 8, 64)
    for bit in range(max_bits):
        mod = bytearray(data)
        mod[bit // 8] ^= (1 << (bit % 8))
        d = sha256(bytes(mod))
        hd = sum(bin(x ^ y).count("1") for x, y in zip(base, d))
        dists.append(hd)
    return {
        "bits_tested": max_bits,
        "mean_flipped_bits": round(sum(dists) / len(dists), 2),
        "min_flipped_bits": min(dists),
        "max_flipped_bits": max(dists),
        "ideal_bits": 128.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Pure-Python SHA-256 / HMAC-SHA256 / HKDF-SHA256 Inspector CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_s = sub.add_parser("sha256"); p_s.add_argument("msg")
    p_a = sub.add_parser("avalanche"); p_a.add_argument("msg")
    p_t = sub.add_parser("trace"); p_t.add_argument("msg")
    args = parser.parse_args()
    raw = args.msg.encode("utf-8")
    if args.cmd == "sha256":
        print(sha256(raw).hex())
    elif args.cmd == "avalanche":
        print(json.dumps(avalanche_report(raw), indent=2))
    elif args.cmd == "trace":
        dig, tr = sha256_trace(raw)
        print(json.dumps({"digest": dig.hex(), "rounds_recorded": len(tr), "round_0": tr[0], "round_63": tr[-1]}, indent=2))


if __name__ == "__main__":
    main()
