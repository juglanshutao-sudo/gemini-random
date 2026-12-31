import math

BOT = 1 << 16
MASK32 = 0xFFFFFFFF


def encode_adaptive(data: bytes) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes")
    freqs = [1] * 256
    total = 256
    low = 0
    rng = MASK32
    out = bytearray()
    out.extend(len(data).to_bytes(4, "big"))

    for sym in data:
        cum = sum(freqs[:sym])
        step = rng // total
        low = (low + cum * step) & MASK32
        rng = step * freqs[sym]

        while ((low ^ (low + rng)) & 0xFF000000) == 0 or rng < BOT:
            if rng < BOT and ((low ^ (low + rng)) & 0xFF000000) != 0:
                rng = (-low) & (BOT - 1)
            out.append((low >> 24) & 0xFF)
            low = (low << 8) & MASK32
            rng = (rng << 8) & MASK32

        freqs[sym] += 1
        total += 1
        if total >= (1 << 15):
            freqs = [(f + 1) >> 1 for f in freqs]
            total = sum(freqs)

    for _ in range(4):
        out.append((low >> 24) & 0xFF)
        low = (low << 8) & MASK32
    return bytes(out)


def decode_adaptive(blob: bytes) -> bytes:
    if not isinstance(blob, (bytes, bytearray)) or len(blob) < 8:
        raise ValueError("Invalid encoded buffer")
    n = int.from_bytes(blob[:4], "big")
    # Adaptive 256-symbol model cannot compress by more than ~256x+64 bytes
    if n > (len(blob) - 4) * 512 + 64:
        raise ValueError("Forged or truncated header length")
    pos = 4
    code = 0
    for _ in range(4):
        code = ((code << 8) | blob[pos]) & MASK32
        pos += 1
    freqs = [1] * 256
    total = 256
    low = 0
    rng = MASK32
    out = bytearray()

    for _ in range(n):
        step = rng // total
        if step == 0 or code < low:
            raise ValueError("Corrupted range-coded stream")
        target = min((code - low) // step, total - 1)
        cum = 0
        sym = 0
        for s in range(256):
            if cum + freqs[s] > target:
                sym = s
                break
            cum += freqs[s]
        out.append(sym)
        low = (low + cum * step) & MASK32
        rng = step * freqs[sym]

        while ((low ^ (low + rng)) & 0xFF000000) == 0 or rng < BOT:
            if rng < BOT and ((low ^ (low + rng)) & 0xFF000000) != 0:
                rng = (-low) & (BOT - 1)
            if pos >= len(blob):
                raise ValueError("Truncated range-coded stream")
            b = blob[pos]
            pos += 1
            code = ((code << 8) | b) & MASK32
            low = (low << 8) & MASK32
            rng = (rng << 8) & MASK32

        freqs[sym] += 1
        total += 1
        if total >= (1 << 15):
            freqs = [(f + 1) >> 1 for f in freqs]
            total = sum(freqs)
    return bytes(out)


def shannon_entropy_bits(data: bytes) -> float:
    if not data:
        return 0.0
    counts = {}
    for b in data:
        counts[b] = counts.get(b, 0) + 1
    n = len(data)
    h = -sum((c / n) * math.log2(c / n) for c in counts.values())
    return 0.0 if h == 0.0 else h
