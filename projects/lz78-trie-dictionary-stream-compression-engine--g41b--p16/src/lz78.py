import struct

MAGIC = b"LZ78"


def compress(data: bytes) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    data = bytes(data)
    tokens = []
    trie = {b"": 0}
    next_id = 1
    cur = b""
    for b in data:
        nxt = cur + bytes([b])
        if nxt in trie:
            cur = nxt
        else:
            tokens.append((trie[cur], b))
            if next_id < 65535:
                trie[nxt] = next_id
                next_id += 1
            cur = b""
    if cur:
        # Emit final prefix with sentinel byte flag (idx, 0) + trailing length marker
        tokens.append((trie[cur], 256))
    out = bytearray(MAGIC)
    out.extend(struct.pack(">I", len(tokens)))
    for idx, sym in tokens:
        out.extend(struct.pack(">HH", idx, sym))
    return bytes(out)


def decompress(blob: bytes) -> bytes:
    if not isinstance(blob, (bytes, bytearray)):
        raise TypeError("blob must be bytes or bytearray")
    blob = bytes(blob)
    if len(blob) < 8 or blob[:4] != MAGIC:
        raise ValueError("invalid LZ78 header")
    (count,) = struct.unpack(">I", blob[4:8])
    if len(blob) != 8 + count * 4:
        raise ValueError("truncated LZ78 stream")
    table = [b""]
    out = bytearray()
    for i in range(count):
        idx, sym = struct.unpack(">HH", blob[8 + i * 4:12 + i * 4])
        if idx >= len(table):
            raise ValueError("invalid LZ78 dictionary index")
        if sym == 256:
            out.extend(table[idx])
        elif sym <= 255:
            phrase = table[idx] + bytes([sym])
            out.extend(phrase)
            if len(table) < 65535:
                table.append(phrase)
        else:
            raise ValueError("invalid LZ78 symbol")
    return bytes(out)
