import hashlib

def encode(obj, max_depth=64, _depth=0):
    if _depth > max_depth:
        raise ValueError("Max Bencode nesting depth exceeded")
    if isinstance(obj, bool):
        raise TypeError("Bencode does not support bool")
    if isinstance(obj, int):
        return f"i{obj}e".encode("ascii")
    if isinstance(obj, bytes):
        return f"{len(obj)}:".encode("ascii") + obj
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return f"{len(b)}:".encode("ascii") + b
    if isinstance(obj, list):
        return b"l" + b"".join(encode(x, max_depth, _depth + 1) for x in obj) + b"e"
    if isinstance(obj, dict):
        items = []
        for k, v in obj.items():
            kb = k.encode("utf-8") if isinstance(k, str) else k
            if not isinstance(kb, bytes):
                raise TypeError("Bencode dict keys must be bytes or str")
            items.append((kb, v))
        items.sort(key=lambda kv: kv[0])
        return b"d" + b"".join(encode(kb, max_depth, _depth + 1) + encode(v, max_depth, _depth + 1) for kb, v in items) + b"e"
    raise TypeError(f"Unsupported type: {type(obj)}")

def _dec(buf, pos, strict=True, max_depth=64, _depth=0):
    if _depth > max_depth:
        raise ValueError("Max Bencode decode depth exceeded")
    if pos >= len(buf):
        raise ValueError("Unexpected EOF in Bencode")
    ch = buf[pos:pos + 1]
    if ch == b"i":
        end = buf.find(b"e", pos + 1)
        if end == -1:
            raise ValueError("Unterminated Bencode integer")
        raw = buf[pos + 1:end]
        if not raw:
            raise ValueError("Empty Bencode integer")
        if strict:
            if raw == b"-0":
                raise ValueError("Negative zero forbidden in canonical Bencode")
            if (len(raw) > 1 and raw[0:1] == b"0") or (raw.startswith(b"-0")):
                raise ValueError("Leading zero forbidden in canonical Bencode")
        try:
            val = int(raw.decode("ascii"))
        except Exception as exc:
            raise ValueError("Invalid Bencode integer") from exc
        return val, end + 1
    if ch == b"l":
        out = []
        cur = pos + 1
        while cur < len(buf) and buf[cur:cur + 1] != b"e":
            v, cur = _dec(buf, cur, strict, max_depth, _depth + 1)
            out.append(v)
        if cur >= len(buf):
            raise ValueError("Unterminated Bencode list")
        return out, cur + 1
    if ch == b"d":
        out = {}
        cur = pos + 1
        prev_key = None
        while cur < len(buf) and buf[cur:cur + 1] != b"e":
            if cur >= len(buf) or not (48 <= buf[cur] <= 57):
                raise ValueError("Bencode dict key must be byte string")
            k, cur = _dec(buf, cur, strict, max_depth, _depth + 1)
            if strict and prev_key is not None and k <= prev_key:
                raise ValueError("Bencode dict keys must be strictly sorted and unique")
            prev_key = k
            v, cur = _dec(buf, cur, strict, max_depth, _depth + 1)
            out[k] = v
        if cur >= len(buf):
            raise ValueError("Unterminated Bencode dict")
        return out, cur + 1
    if 48 <= buf[pos] <= 57:
        colon = buf.find(b":", pos)
        if colon == -1:
            raise ValueError("Missing colon in Bencode byte string")
        raw_len = buf[pos:colon]
        if strict and len(raw_len) > 1 and raw_len[0:1] == b"0":
            raise ValueError("Leading zero in string length")
        slen = int(raw_len.decode("ascii"))
        start = colon + 1
        if slen < 0 or start + slen > len(buf):
            raise ValueError("Truncated Bencode byte string")
        return buf[start:start + slen], start + slen
    raise ValueError(f"Invalid Bencode token at {pos}")

def decode(buf, strict=True, max_depth=64):
    if not isinstance(buf, (bytes, bytearray)):
        raise TypeError("Input must be bytes")
    val, end = _dec(bytes(buf), 0, strict=strict, max_depth=max_depth)
    if strict and end != len(buf):
        raise ValueError("Trailing bytes after Bencode payload")
    return val

def torrent_info_hash(metainfo_bytes):
    meta = decode(metainfo_bytes, strict=True)
    if not isinstance(meta, dict) or b"info" not in meta:
        raise ValueError("Missing 'info' dictionary")
    return hashlib.sha1(encode(meta[b"info"])).hexdigest()
