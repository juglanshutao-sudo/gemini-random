import datetime, struct

class ObjectId:
    def __init__(self, raw):
        if isinstance(raw, str):
            raw = bytes.fromhex(raw)
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != 12:
            raise ValueError("ObjectId must be 12 bytes")
        self.raw = bytes(raw)
    def __eq__(self, other):
        return isinstance(other, ObjectId) and self.raw == other.raw
    def hex(self):
        return self.raw.hex()

class Binary:
    def __init__(self, data, subtype=0):
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("Binary data must be bytes or bytearray")
        if isinstance(subtype, bool) or not isinstance(subtype, int) or not (0 <= subtype <= 255):
            raise ValueError("Binary subtype must be an int in 0..255")
        self.data = bytes(data)
        self.subtype = subtype
    def __eq__(self, other):
        return isinstance(other, Binary) and self.data == other.data and self.subtype == other.subtype

def _encode_cstring(s):
    b = s.encode("utf-8")
    if b"\x00" in b:
        raise ValueError("Key/cstring cannot contain NUL byte")
    return b + b"\x00"

def encode_document(doc, max_depth=64, _depth=0):
    if _depth > max_depth:
        raise ValueError("Max BSON nesting depth exceeded")
    if not isinstance(doc, dict):
        raise TypeError("Top-level BSON object must be dict")
    parts = []
    for k, v in doc.items():
        if not isinstance(k, str):
            raise TypeError("BSON keys must be str")
        ek = _encode_cstring(k)
        if isinstance(v, bool):
            parts.append(b"\x08" + ek + (b"\x01" if v else b"\x00"))
        elif isinstance(v, int):
            if -2147483648 <= v <= 2147483647:
                parts.append(b"\x10" + ek + struct.pack("<i", v))
            elif -9223372036854775808 <= v <= 9223372036854775807:
                parts.append(b"\x12" + ek + struct.pack("<q", v))
            else:
                raise OverflowError("Integer out of BSON int64 range")
        elif isinstance(v, float):
            parts.append(b"\x01" + ek + struct.pack("<d", v))
        elif isinstance(v, str):
            b = v.encode("utf-8") + b"\x00"
            parts.append(b"\x02" + ek + struct.pack("<i", len(b)) + b)
        elif isinstance(v, Binary):
            parts.append(b"\x05" + ek + struct.pack("<iB", len(v.data), v.subtype) + v.data)
        elif isinstance(v, (bytes, bytearray)):
            parts.append(b"\x05" + ek + struct.pack("<iB", len(v), 0) + bytes(v))
        elif isinstance(v, ObjectId):
            parts.append(b"\x07" + ek + v.raw)
        elif v is None:
            parts.append(b"\x0a" + ek)
        elif isinstance(v, datetime.datetime):
            dt_utc = v.replace(tzinfo=datetime.timezone.utc) if v.tzinfo is None else v.astimezone(datetime.timezone.utc)
            ms = int(round(dt_utc.timestamp() * 1000))
            parts.append(b"\x09" + ek + struct.pack("<q", ms))
        elif isinstance(v, dict):
            parts.append(b"\x03" + ek + encode_document(v, max_depth, _depth + 1))
        elif isinstance(v, list):
            arr_doc = {str(i): item for i, item in enumerate(v)}
            parts.append(b"\x04" + ek + encode_document(arr_doc, max_depth, _depth + 1))
        else:
            raise TypeError(f"Unsupported BSON type: {type(v)}")
    body = b"".join(parts) + b"\x00"
    return struct.pack("<i", len(body) + 4) + body

def _require(cur, need, limit):
    if cur + need > limit:
        raise ValueError("Truncated BSON element")

def _decode_doc(buf, pos, strict=True, max_depth=64, _depth=0):
    if _depth > max_depth:
        raise ValueError("Max BSON decode depth exceeded")
    if pos + 5 > len(buf):
        raise ValueError("Truncated BSON document")
    size = struct.unpack_from("<i", buf, pos)[0]
    end = pos + size
    if size < 5 or end > len(buf) or buf[end - 1] != 0:
        raise ValueError("Invalid BSON document size or terminator")
    limit = end - 1
    cur = pos + 4
    out = {}
    while cur < limit:
        etype = buf[cur]; cur += 1
        nul = buf.find(b"\x00", cur, limit)
        if nul == -1:
            raise ValueError("Unterminated BSON key")
        key = buf[cur:nul].decode("utf-8")
        cur = nul + 1
        if strict and key in out:
            raise ValueError(f"Duplicate BSON key: {key}")
        if etype == 0x01:
            _require(cur, 8, limit)
            val = struct.unpack_from("<d", buf, cur)[0]; cur += 8
        elif etype == 0x02:
            _require(cur, 4, limit)
            slen = struct.unpack_from("<i", buf, cur)[0]; cur += 4
            if slen < 1 or cur + slen > limit or buf[cur + slen - 1] != 0:
                raise ValueError("Invalid BSON string")
            val = buf[cur:cur + slen - 1].decode("utf-8"); cur += slen
        elif etype == 0x03:
            val, cur = _decode_doc(buf, cur, strict, max_depth, _depth + 1)
            if cur > limit:
                raise ValueError("Embedded document exceeds parent bounds")
        elif etype == 0x04:
            sub, cur = _decode_doc(buf, cur, strict, max_depth, _depth + 1)
            if cur > limit:
                raise ValueError("Embedded array exceeds parent bounds")
            expected_keys = [str(i) for i in range(len(sub))]
            if list(sub.keys()) != expected_keys:
                raise ValueError("Invalid or non-sequential BSON array keys")
            val = [sub[k] for k in expected_keys]
        elif etype == 0x05:
            _require(cur, 5, limit)
            blen = struct.unpack_from("<i", buf, cur)[0]; cur += 4
            subtype = buf[cur]; cur += 1
            if blen < 0 or cur + blen > limit:
                raise ValueError("Invalid BSON binary")
            raw_b = bytes(buf[cur:cur + blen]); cur += blen
            val = raw_b if subtype == 0 else Binary(raw_b, subtype)
        elif etype == 0x07:
            _require(cur, 12, limit)
            val = ObjectId(buf[cur:cur + 12]); cur += 12
        elif etype == 0x08:
            _require(cur, 1, limit)
            bval = buf[cur]; cur += 1
            if strict and bval not in (0, 1):
                raise ValueError("Non-canonical BSON bool")
            val = bool(bval)
        elif etype == 0x09:
            _require(cur, 8, limit)
            ms = struct.unpack_from("<q", buf, cur)[0]; cur += 8
            try:
                val = datetime.datetime.fromtimestamp(ms / 1000.0, tz=datetime.timezone.utc)
            except (OverflowError, OSError, ValueError) as exc:
                raise ValueError("BSON UTC datetime out of range") from exc
        elif etype == 0x0A:
            val = None
        elif etype == 0x10:
            _require(cur, 4, limit)
            val = struct.unpack_from("<i", buf, cur)[0]; cur += 4
        elif etype == 0x12:
            _require(cur, 8, limit)
            val = struct.unpack_from("<q", buf, cur)[0]; cur += 8
        else:
            raise ValueError(f"Unsupported BSON type byte: 0x{etype:02x}")
        out[key] = val
    return out, end

def decode_document(buf, strict=True, max_depth=64):
    doc, end = _decode_doc(buf, 0, strict=strict, max_depth=max_depth)
    if strict and end != len(buf):
        raise ValueError("Trailing bytes after BSON document")
    return doc
