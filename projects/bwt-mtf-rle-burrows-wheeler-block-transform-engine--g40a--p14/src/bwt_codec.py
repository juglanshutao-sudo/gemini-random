import struct

MAGIC = b"BWT1"


def _require_bytes(data, name="data"):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError(f"{name} must be bytes or bytearray")
    return bytes(data)


def bwt_encode(data: bytes):
    data = _require_bytes(data)
    n = len(data)
    if n == 0:
        return b"", 0
    doubled = data + data
    order = sorted(range(n), key=lambda i: doubled[i:i + n])
    last = bytes(doubled[i + n - 1] for i in order)
    primary = order.index(0)
    return last, primary


def bwt_decode(last: bytes, primary: int) -> bytes:
    last = _require_bytes(last, "last")
    if isinstance(primary, bool) or not isinstance(primary, int):
        raise ValueError("primary index must be an integer")
    n = len(last)
    if n == 0:
        if primary != 0:
            raise ValueError("primary index must be 0 for empty block")
        return b""
    if primary < 0 or primary >= n:
        raise ValueError("primary index out of range")
    counts = [0] * 256
    for b in last:
        counts[b] += 1
    starts = [0] * 256
    tot = 0
    for i in range(256):
        starts[i] = tot
        tot += counts[i]
    seen = [0] * 256
    lf = [0] * n
    for i, b in enumerate(last):
        lf[i] = starts[b] + seen[b]
        seen[b] += 1
    out = bytearray(n)
    idx = primary
    for pos in range(n - 1, -1, -1):
        out[pos] = last[idx]
        idx = lf[idx]
    return bytes(out)


def mtf_encode(data: bytes) -> bytes:
    data = _require_bytes(data)
    alpha = list(range(256))
    out = bytearray()
    for b in data:
        pos = alpha.index(b)
        out.append(pos)
        if pos:
            alpha.pop(pos)
            alpha.insert(0, b)
    return bytes(out)


def mtf_decode(data: bytes) -> bytes:
    data = _require_bytes(data)
    alpha = list(range(256))
    out = bytearray()
    for pos in data:
        b = alpha[pos]
        out.append(b)
        if pos:
            alpha.pop(pos)
            alpha.insert(0, b)
    return bytes(out)


def rle_zero_encode(data: bytes) -> bytes:
    data = _require_bytes(data)
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        if data[i] == 0:
            run = 0
            while i < n and data[i] == 0 and run < 255:
                run += 1
                i += 1
            out.append(0)
            out.append(run)
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def rle_zero_decode(data: bytes) -> bytes:
    data = _require_bytes(data)
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        if data[i] == 0:
            if i + 1 >= n or data[i + 1] == 0:
                raise ValueError("truncated or invalid zero run")
            out.extend(bytes(data[i + 1]))
            i += 2
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def compress_block(data: bytes) -> bytes:
    last, primary = bwt_encode(data)
    payload = rle_zero_encode(mtf_encode(last))
    return MAGIC + struct.pack(">I", primary) + payload


def decompress_block(blob: bytes) -> bytes:
    blob = _require_bytes(blob, "blob")
    if len(blob) < 8 or blob[:4] != MAGIC:
        raise ValueError("invalid BWT1 header")
    (primary,) = struct.unpack(">I", blob[4:8])
    last = mtf_decode(rle_zero_decode(blob[8:]))
    return bwt_decode(last, primary)
