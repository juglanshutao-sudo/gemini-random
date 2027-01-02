"""Pure-Python Block Compression Engine (V2): LZW Dictionary Coding vs LZ4 Block Format Coding."""
import struct


def _validate_max_codes(max_codes: int):
    if not isinstance(max_codes, int) or not (256 <= max_codes <= 65535):
        raise ValueError(f"max_codes must be an integer in [256, 65535], got {max_codes}")


def lzw_compress(data: bytes, max_codes: int = 4096) -> bytes:
    _validate_max_codes(max_codes)
    if not data:
        return b""
    dictionary = {bytes([i]): i for i in range(256)}
    next_code = 256
    w = bytes([data[0]])
    codes = []
    for b in data[1:]:
        wc = w + bytes([b])
        if wc in dictionary:
            w = wc
        else:
            codes.append(dictionary[w])
            if next_code < max_codes:
                dictionary[wc] = next_code
                next_code += 1
            w = bytes([b])
    codes.append(dictionary[w])
    return struct.pack(f">{len(codes)}H", *codes)


def lzw_decompress(payload: bytes, max_codes: int = 4096) -> bytes:
    _validate_max_codes(max_codes)
    if not payload:
        return b""
    if len(payload) % 2 != 0:
        raise ValueError("Corrupted LZW payload length")
    codes = struct.unpack(f">{len(payload)//2}H", payload)
    dictionary = {i: bytes([i]) for i in range(256)}
    next_code = 256
    if codes[0] not in dictionary:
        raise ValueError(f"Invalid initial LZW code: {codes[0]}")
    w = dictionary[codes[0]]
    out = [w]
    for k in codes[1:]:
        if k in dictionary:
            entry = dictionary[k]
        elif k == next_code:
            entry = w + w[:1]
        else:
            raise ValueError(f"Invalid LZW code: {k}")
        out.append(entry)
        if next_code < max_codes:
            dictionary[next_code] = w + entry[:1]
            next_code += 1
        w = entry
    return b"".join(out)


def _write_ext_len(out: bytearray, length: int):
    while length >= 255:
        out.append(255)
        length -= 255
    out.append(length)


def lz4_block_compress(data: bytes) -> bytes:
    """LZ4-compatible block format encoder (token + ext literal len + literals + 16-bit LE offset + ext match len)."""
    n = len(data)
    if n == 0:
        return b""
    out = bytearray()
    table = {}
    anchor = 0
    pos = 0
    min_match = 4
    limit = n - 12

    while pos < limit:
        seq = data[pos : pos + 4]
        ref = table.get(seq)
        table[seq] = pos
        if ref is not None and 0 < pos - ref <= 65535 and data[ref : ref + 4] == seq:
            mlen = 4
            while pos + mlen < n - 5 and data[ref + mlen] == data[pos + mlen]:
                mlen += 1
            lit_len = pos - anchor
            tok_lit = min(lit_len, 15)
            tok_mat = min(mlen - min_match, 15)
            out.append((tok_lit << 4) | tok_mat)
            if lit_len >= 15:
                _write_ext_len(out, lit_len - 15)
            out.extend(data[anchor:pos])
            out.extend(struct.pack("<H", pos - ref))
            if mlen - min_match >= 15:
                _write_ext_len(out, mlen - min_match - 15)
            pos += mlen
            anchor = pos
        else:
            pos += 1

    lit_len = n - anchor
    tok_lit = min(lit_len, 15)
    out.append(tok_lit << 4)
    if lit_len >= 15:
        _write_ext_len(out, lit_len - 15)
    out.extend(data[anchor:n])
    return bytes(out)


def lz4_block_decompress(payload: bytes) -> bytes:
    if not payload:
        return b""
    out = bytearray()
    i = 0
    n = len(payload)
    while i < n:
        token = payload[i]
        i += 1
        lit_len = token >> 4
        if lit_len == 15:
            while True:
                if i >= n:
                    raise ValueError("Truncated LZ4 literal length")
                b = payload[i]
                i += 1
                lit_len += b
                if b != 255:
                    break
        if i + lit_len > n:
            raise ValueError("Truncated LZ4 literals")
        out.extend(payload[i : i + lit_len])
        i += lit_len
        if i >= n:
            break
        if i + 2 > n:
            raise ValueError("Truncated LZ4 match offset")
        offset = struct.unpack("<H", payload[i : i + 2])[0]
        i += 2
        if offset == 0 or offset > len(out):
            raise ValueError(f"Invalid LZ4 match offset: {offset}")
        mat_len = (token & 0x0F) + 4
        if (token & 0x0F) == 15:
            while True:
                if i >= n:
                    raise ValueError("Truncated LZ4 match length")
                b = payload[i]
                i += 1
                mat_len += b
                if b != 255:
                    break
        for _ in range(mat_len):
            out.append(out[-offset])
    return bytes(out)
