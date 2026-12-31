import struct

MAGIC = b"ARC1"
TOP = 1 << 24
BOT = 1 << 16


def encode_bytes(data: bytes) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    data = bytes(data)
    n = len(data)
    if n == 0:
        return MAGIC + struct.pack(">I", 0)
    freq = [1] * 256
    total = 256
    low = 0
    rng = 0xFFFFFFFF
    out = bytearray()

    for sym in data:
        cum = sum(freq[:sym])
        step = rng // total
        low += cum * step
        rng = freq[sym] * step
        freq[sym] += 1
        total += 1
        if total >= 1 << 15:
            freq = [(f + 1) >> 1 for f in freq]
            total = sum(freq)
        while True:
            if (low ^ (low + rng)) < TOP:
                out.append((low >> 24) & 0xFF)
                low = (low << 8) & 0xFFFFFFFF
                rng = (rng << 8) & 0xFFFFFFFF
            elif rng < BOT:
                rng = ((-low) & (BOT - 1))
                out.append((low >> 24) & 0xFF)
                low = (low << 8) & 0xFFFFFFFF
                rng = (rng << 8) & 0xFFFFFFFF
            else:
                break
    for _ in range(4):
        out.append((low >> 24) & 0xFF)
        low = (low << 8) & 0xFFFFFFFF
    return MAGIC + struct.pack(">I", n) + bytes(out)


def decode_bytes(blob: bytes) -> bytes:
    if not isinstance(blob, (bytes, bytearray)):
        raise TypeError("blob must be bytes or bytearray")
    blob = bytes(blob)
    if len(blob) < 8 or blob[:4] != MAGIC:
        raise ValueError("invalid ARC1 header")
    (n,) = struct.unpack(">I", blob[4:8])
    if n == 0:
        return b""
    buf = blob[8:]
    pos = 0

    def next_byte():
        nonlocal pos
        if pos < len(buf):
            b = buf[pos]; pos += 1; return b
        return 0

    code = 0
    for _ in range(4):
        code = ((code << 8) | next_byte()) & 0xFFFFFFFF
    freq = [1] * 256
    total = 256
    low = 0
    rng = 0xFFFFFFFF
    out = bytearray(n)

    for i in range(n):
        step = rng // total
        target = (code - low) // step
        cum = 0
        sym = 0
        while sym < 255 and cum + freq[sym] <= target:
            cum += freq[sym]
            sym += 1
        out[i] = sym
        low += cum * step
        rng = freq[sym] * step
        freq[sym] += 1
        total += 1
        if total >= 1 << 15:
            freq = [(f + 1) >> 1 for f in freq]
            total = sum(freq)
        while True:
            if (low ^ (low + rng)) < TOP:
                low = (low << 8) & 0xFFFFFFFF
                rng = (rng << 8) & 0xFFFFFFFF
                code = ((code << 8) | next_byte()) & 0xFFFFFFFF
            elif rng < BOT:
                rng = ((-low) & (BOT - 1))
                low = (low << 8) & 0xFFFFFFFF
                rng = (rng << 8) & 0xFFFFFFFF
                code = ((code << 8) | next_byte()) & 0xFFFFFFFF
            else:
                break
    return bytes(out)
