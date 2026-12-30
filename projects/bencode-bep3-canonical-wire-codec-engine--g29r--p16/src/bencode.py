import hashlib, re

_STRICT_INT_RE = re.compile(rb"^(?:0|-?[1-9][0-9]*)$")
_STRICT_LEN_RE = re.compile(rb"^(?:0|[1-9][0-9]*)$")


def encode(obj, max_depth=64, _depth=0):
    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 1:
        raise ValueError("max_depth must be an integer >= 1")
    if isinstance(obj, bool):
        raise TypeError("Bencode does not support bool")
    if isinstance(obj, int):
        return b"i" + str(obj).encode("ascii") + b"e"
    if isinstance(obj, bytes):
        return str(len(obj)).encode("ascii") + b":" + obj
    if isinstance(obj, str):
        raw = obj.encode("utf-8")
        return str(len(raw)).encode("ascii") + b":" + raw
    if isinstance(obj, (list, tuple)):
        if _depth >= max_depth:
            raise ValueError("Maximum nesting depth exceeded")
        return b"l" + b"".join(encode(x, max_depth, _depth + 1) for x in obj) + b"e"
    if isinstance(obj, dict):
        if _depth >= max_depth:
            raise ValueError("Maximum nesting depth exceeded")
        norm = {}
        for k, v in obj.items():
            if isinstance(k, str):
                kb = k.encode("utf-8")
            elif isinstance(k, bytes):
                kb = k
            else:
                raise TypeError("Bencode dict keys must be bytes or str")
            if kb in norm:
                raise ValueError(f"Duplicate canonical dictionary key after UTF-8 normalization: {kb!r}")
            norm[kb] = v
        items = sorted(norm.items(), key=lambda kv: kv[0])
        return b"d" + b"".join(encode(k, max_depth, _depth + 1) + encode(v, max_depth, _depth + 1) for k, v in items) + b"e"
    raise TypeError(f"Unsupported bencode type: {type(obj).__name__}")


def decode(data: bytes, strict=True, max_depth=64):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("Input must be bytes")
    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 1:
        raise ValueError("max_depth must be an integer >= 1")
    buf = bytes(data)
    n = len(buf)

    def parse(idx, depth):
        if idx >= n:
            raise ValueError("Unexpected EOF")
        ch = buf[idx:idx + 1]
        if ch == b"i":
            end = buf.find(b"e", idx + 1)
            if end == -1:
                raise ValueError("Unterminated integer")
            num_b = buf[idx + 1:end]
            if not num_b:
                raise ValueError("Empty integer")
            if strict and not _STRICT_INT_RE.match(num_b):
                raise ValueError(f"Non-canonical integer per BEP-3: {num_b!r}")
            return int(num_b.decode("ascii")), end + 1
        if ch == b"l":
            if depth >= max_depth:
                raise ValueError("Maximum nesting depth exceeded")
            idx += 1
            out = []
            while idx < n and buf[idx:idx + 1] != b"e":
                val, idx = parse(idx, depth + 1)
                out.append(val)
            if idx >= n:
                raise ValueError("Unterminated list")
            return out, idx + 1
        if ch == b"d":
            if depth >= max_depth:
                raise ValueError("Maximum nesting depth exceeded")
            idx += 1
            out = {}
            prev_key = None
            while idx < n and buf[idx:idx + 1] != b"e":
                if not buf[idx:idx + 1].isdigit():
                    raise ValueError("Dict key must be byte string")
                k, idx = parse(idx, depth + 1)
                if strict and prev_key is not None and k <= prev_key:
                    raise ValueError("Dict keys not strictly sorted / duplicate key")
                prev_key = k
                v, idx = parse(idx, depth + 1)
                out[k] = v
            if idx >= n:
                raise ValueError("Unterminated dict")
            return out, idx + 1
        if ch.isdigit():
            colon = buf.find(b":", idx)
            if colon == -1:
                raise ValueError("Missing colon in byte string")
            len_b = buf[idx:colon]
            if strict and not _STRICT_LEN_RE.match(len_b):
                raise ValueError(f"Non-canonical byte-string length per BEP-3: {len_b!r}")
            length = int(len_b.decode("ascii"))
            start = colon + 1
            end = start + length
            if end > n:
                raise ValueError("Truncated byte string")
            return buf[start:end], end
        raise ValueError(f"Invalid bencode token at offset {idx}")

    val, end = parse(0, 0)
    if strict and end != n:
        raise ValueError(f"Trailing bytes after bencode payload ({n - end} bytes)")
    return val


def torrent_info_hash(metainfo_bytes: bytes) -> str:
    obj = decode(metainfo_bytes, strict=True)
    if not isinstance(obj, dict) or b"info" not in obj:
        raise ValueError("Not a valid torrent metainfo dict with b'info'")
    return hashlib.sha1(encode(obj[b"info"])).hexdigest()
