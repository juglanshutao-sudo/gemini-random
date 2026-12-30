"""Pure-Python RFC 8439 ChaCha20-Poly1305 AEAD cipher implementation (V2)."""
from __future__ import annotations

import hmac
import struct

MASK32 = 0xFFFFFFFF


def _rotl32(v: int, n: int) -> int:
    return ((v << n) & MASK32) | (v >> (32 - n))


def quarter_round(state: list[int], a: int, b: int, c: int, d: int):
    state[a] = (state[a] + state[b]) & MASK32; state[d] ^= state[a]; state[d] = _rotl32(state[d], 16)
    state[c] = (state[c] + state[d]) & MASK32; state[b] ^= state[c]; state[b] = _rotl32(state[b], 12)
    state[a] = (state[a] + state[b]) & MASK32; state[d] ^= state[a]; state[d] = _rotl32(state[d], 8)
    state[c] = (state[c] + state[d]) & MASK32; state[b] ^= state[c]; state[b] = _rotl32(state[b], 7)


def chacha20_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("ChaCha20 requires 32-byte key and 12-byte nonce")
    if not (0 <= counter <= MASK32):
        raise OverflowError("ChaCha20 32-bit block counter out of range [0, 2^32-1]")
    constants = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)
    key_words = struct.unpack("<8I", key)
    nonce_words = struct.unpack("<3I", nonce)
    state = list(constants) + list(key_words) + [counter] + list(nonce_words)
    working = state.copy()
    for _ in range(10):
        quarter_round(working, 0, 4, 8, 12)
        quarter_round(working, 1, 5, 9, 13)
        quarter_round(working, 2, 6, 10, 14)
        quarter_round(working, 3, 7, 11, 15)
        quarter_round(working, 0, 5, 10, 15)
        quarter_round(working, 1, 6, 11, 12)
        quarter_round(working, 2, 7, 8, 13)
        quarter_round(working, 3, 4, 9, 14)
    out = [(working[i] + state[i]) & MASK32 for i in range(16)]
    return struct.pack("<16I", *out)


def chacha20_encrypt(key: bytes, counter: int, nonce: bytes, plaintext: bytes) -> bytes:
    if not (0 <= counter <= MASK32):
        raise OverflowError("ChaCha20 32-bit block counter out of range [0, 2^32-1]")
    num_blocks = (len(plaintext) + 63) // 64
    if num_blocks > 0 and counter + num_blocks - 1 > MASK32:
        raise OverflowError("ChaCha20 32-bit block counter overflow (keystream wraparound forbidden)")
    out = bytearray()
    for blk_idx in range(num_blocks):
        ks = chacha20_block(key, counter + blk_idx, nonce)
        chunk = plaintext[blk_idx * 64:(blk_idx + 1) * 64]
        out.extend(b ^ k for b, k in zip(chunk, ks))
    return bytes(out)


def poly1305_mac(msg: bytes, one_time_key: bytes) -> bytes:
    if len(one_time_key) != 32:
        raise ValueError("Poly1305 requires 32-byte one-time key")
    r = int.from_bytes(one_time_key[:16], "little")
    r &= 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(one_time_key[16:], "little")
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(msg), 16):
        block = msg[i:i + 16]
        n = int.from_bytes(block + b"\x01", "little")
        acc = ((acc + n) * r) % p
    acc = (acc + s) & ((1 << 128) - 1)
    return acc.to_bytes(16, "little")


def _pad16(x: bytes) -> bytes:
    rem = len(x) % 16
    return b"" if rem == 0 else b"\x00" * (16 - rem)


def aead_encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes) -> tuple[bytes, bytes]:
    otk = chacha20_block(key, 0, nonce)[:32]
    ct = chacha20_encrypt(key, 1, nonce, plaintext)
    mac_data = aad + _pad16(aad) + ct + _pad16(ct) + struct.pack("<QQ", len(aad), len(ct))
    tag = poly1305_mac(mac_data, otk)
    return ct, tag


def aead_decrypt(key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes, tag: bytes) -> bytes:
    if len(tag) != 16:
        raise ValueError("Poly1305 authentication tag must be exactly 16 bytes")
    otk = chacha20_block(key, 0, nonce)[:32]
    mac_data = aad + _pad16(aad) + ciphertext + _pad16(ciphertext) + struct.pack("<QQ", len(aad), len(ciphertext))
    expected = poly1305_mac(mac_data, otk)
    if not hmac.compare_digest(expected, tag):
        raise ValueError("Poly1305 authentication tag mismatch")
    return chacha20_encrypt(key, 1, nonce, ciphertext)
