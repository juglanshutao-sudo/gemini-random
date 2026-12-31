import struct

MAX_DICT = 65535


def compress(data: bytes) -> bytes:
    """LZ78 dictionary stream compressor with O(1) integer node-ID trie transitions and 16-bit dictionary freeze."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    raw = bytes(data)
    children: dict[tuple[int, int], int] = {}
    next_id = 1
    tokens: list[tuple[int, int]] = []
    cur = 0
    for b in raw:
        nxt = children.get((cur, b))
        if nxt is not None:
            cur = nxt
        else:
            tokens.append((cur, b))
            if next_id <= MAX_DICT:
                children[(cur, b)] = next_id
                next_id += 1
            cur = 0
    if cur != 0:
        # Final trailing-match sentinel (idx, 256) permitted only as last token
        tokens.append((cur, 256))
    out = bytearray(b"LZ78")
    out.extend(struct.pack(">I", len(tokens)))
    for idx, sym in tokens:
        out.extend(struct.pack(">HH", idx, sym))
    return bytes(out)


def decompress(blob: bytes) -> bytes:
    if not isinstance(blob, (bytes, bytearray)):
        raise TypeError("blob must be bytes or bytearray")
    if len(blob) < 8 or blob[:4] != b"LZ78":
        raise ValueError("Invalid LZ78 header")
    count = struct.unpack(">I", blob[4:8])[0]
    if len(blob) != 8 + 4 * count:
        raise ValueError("Truncated or malformed LZ78 payload")
    table: list[bytes] = [b""]
    out = bytearray()
    pos = 8
    for i in range(count):
        idx, sym = struct.unpack(">HH", blob[pos : pos + 4])
        pos += 4
        if idx >= len(table):
            raise ValueError(f"Invalid LZ78 dictionary index: {idx}")
        if sym == 256:
            if i != count - 1:
                raise ValueError("Mid-stream EOF sentinel (sym=256) is not allowed")
            out.extend(table[idx])
        elif sym < 256:
            phrase = table[idx] + bytes([sym])
            out.extend(phrase)
            if len(table) <= MAX_DICT:
                table.append(phrase)
        else:
            raise ValueError(f"Invalid LZ78 symbol: {sym}")
    return bytes(out)
