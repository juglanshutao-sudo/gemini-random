import struct
import zlib

TOP = 1 << 24
BOT = 1 << 16
MAX_TOTAL = 1 << 15


def encode_bytes(data: bytes) -> bytes:
    """Adaptive order-0 range coder with 32-bit length + CRC32 integrity header."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    raw = bytes(data)
    n = len(raw)
    crc = zlib.crc32(raw) & 0xFFFFFFFF
    if n == 0:
        return b"ARC2" + struct.pack(">II", 0, crc)
    freq = [1] * 256
    total = 256
    low = 0
    rng = 0xFFFFFFFF
    out = bytearray()

    for b in raw:
        cum = sum(freq[:b])
        f = freq[b]
        rng //= total
        low += cum * rng
        rng *= f
        while True:
            if (low ^ (low + rng)) < TOP:
                pass
            elif rng < BOT:
                rng = (-low) & (BOT - 1)
            else:
                break
            out.append((low >> 24) & 0xFF)
            low = (low << 8) & 0xFFFFFFFF
            rng = (rng << 8) & 0xFFFFFFFF
        freq[b] += 1
        total += 1
        if total >= MAX_TOTAL:
            freq = [(c + 1) >> 1 for c in freq]
            total = sum(freq)

    for _ in range(4):
        out.append((low >> 24) & 0xFF)
        low = (low << 8) & 0xFFFFFFFF
    return b"ARC2" + struct.pack(">II", n, crc) + bytes(out)


def decode_bytes(blob: bytes, max_output_bytes: int = 64 * 1024 * 1024) -> bytes:
    if not isinstance(blob, (bytes, bytearray)):
        raise TypeError("blob must be bytes or bytearray")
    if len(blob) < 12 or blob[:4] != b"ARC2":
        raise ValueError("Invalid ARC2 header")
    n, expected_crc = struct.unpack(">II", blob[4:12])
    if n > max_output_bytes:
        raise ValueError(f"Declared output length {n} exceeds max_output_bytes={max_output_bytes}")
    if n == 0:
        if expected_crc != 0:
            raise ValueError("CRC32 mismatch on empty stream")
        return b""
    buf = blob[12:]
    if len(buf) < 4:
        raise ValueError("Truncated ARC2 payload")
    pos = 0

    def next_byte() -> int:
        nonlocal pos
        if pos < len(buf):
            b = buf[pos]
            pos += 1
            return b
        return 0

    code = 0
    for _ in range(4):
        code = ((code << 8) | next_byte()) & 0xFFFFFFFF

    freq = [1] * 256
    total = 256
    low = 0
    rng = 0xFFFFFFFF
    out = bytearray()

    for _ in range(n):
        rng //= total
        if rng == 0:
            raise ValueError("Corrupted ARC2 stream (zero range)")
        target = min((code - low) // rng, total - 1)
        cum = 0
        sym = 0
        for s in range(256):
            if cum + freq[s] > target:
                sym = s
                break
            cum += freq[s]
        out.append(sym)
        low += cum * rng
        rng *= freq[sym]
        while True:
            if (low ^ (low + rng)) < TOP:
                pass
            elif rng < BOT:
                rng = (-low) & (BOT - 1)
                if rng == 0:
                    raise ValueError("Corrupted ARC2 stream (zero range)")
            else:
                break
            code = ((code << 8) | next_byte()) & 0xFFFFFFFF
            low = (low << 8) & 0xFFFFFFFF
            rng = (rng << 8) & 0xFFFFFFFF
        freq[sym] += 1
        total += 1
        if total >= MAX_TOTAL:
            freq = [(c + 1) >> 1 for c in freq]
            total = sum(freq)

    res = bytes(out)
    if (zlib.crc32(res) & 0xFFFFFFFF) != expected_crc:
        raise ValueError("CRC32 mismatch: truncated or corrupted ARC2 stream")
    return res
