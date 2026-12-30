import struct
from dataclasses import dataclass

MAX_UINT32 = 0xFFFFFFFF

@dataclass(frozen=True)
class ExtType:
    code: int
    data: bytes

@dataclass(frozen=True)
class Timestamp:
    seconds: int
    nanoseconds: int = 0

def encode_timestamp(ts: Timestamp) -> ExtType:
    if not (0 <= ts.nanoseconds <= 999_999_999):
        raise ValueError("nanoseconds must be in [0, 999999999]")
    if (ts.seconds >> 34) == 0:
        data64 = (ts.nanoseconds << 34) | ts.seconds
        if (data64 & 0xFFFFFFFF00000000) == 0:
            return ExtType(-1, struct.pack(">I", data64))
        return ExtType(-1, struct.pack(">Q", data64))
    return ExtType(-1, struct.pack(">Iq", ts.nanoseconds, ts.seconds))

def decode_timestamp(ext: ExtType) -> Timestamp:
    if ext.code != -1:
        raise ValueError("Not a MessagePack Timestamp ext (-1)")
    n = len(ext.data)
    if n == 4:
        return Timestamp(struct.unpack(">I", ext.data)[0], 0)
    if n == 8:
        v = struct.unpack(">Q", ext.data)[0]
        ns = v >> 34
        if ns > 999_999_999:
            raise ValueError("Invalid 64-bit timestamp nanoseconds (> 999999999)")
        return Timestamp(v & 0x3FFFFFFFF, ns)
    if n == 12:
        ns, sec = struct.unpack(">Iq", ext.data)
        if ns > 999_999_999:
            raise ValueError("Invalid 96-bit timestamp nanoseconds (> 999999999)")
        return Timestamp(sec, ns)
    raise ValueError(f"Invalid timestamp ext length: {n}")

def dumps(obj, use_float32=False, max_depth=64) -> bytes:
    out = bytearray()
    _pack(obj, out, use_float32, 0, max_depth)
    return bytes(out)

def _pack(obj, out: bytearray, use_float32: bool, depth: int, max_depth: int):
    if depth > max_depth:
        raise ValueError("Maximum nesting depth exceeded")
    if obj is None:
        out.append(0xC0)
    elif isinstance(obj, bool):
        out.append(0xC3 if obj else 0xC2)
    elif isinstance(obj, int):
        if 0 <= obj <= 0x7F: out.append(obj)
        elif -32 <= obj < 0: out.append(obj & 0xFF)
        elif obj >= 0:
            if obj <= 0xFF: out.extend(struct.pack(">BB", 0xCC, obj))
            elif obj <= 0xFFFF: out.extend(struct.pack(">BH", 0xCD, obj))
            elif obj <= 0xFFFFFFFF: out.extend(struct.pack(">BI", 0xCE, obj))
            elif obj <= 0xFFFFFFFFFFFFFFFF: out.extend(struct.pack(">BQ", 0xCF, obj))
            else: raise OverflowError("Integer exceeds uint64")
        else:
            if obj >= -128: out.extend(struct.pack(">Bb", 0xD0, obj))
            elif obj >= -32768: out.extend(struct.pack(">Bh", 0xD1, obj))
            elif obj >= -2147483648: out.extend(struct.pack(">Bi", 0xD2, obj))
            elif obj >= -9223372036854775808: out.extend(struct.pack(">Bq", 0xD3, obj))
            else: raise OverflowError("Integer below int64")
    elif isinstance(obj, float):
        if use_float32:
            out.extend(struct.pack(">Bf", 0xCA, obj))
        else:
            out.extend(struct.pack(">Bd", 0xCB, obj))
    elif isinstance(obj, str):
        try:
            b = obj.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError(f"Invalid UTF-8 string: {exc}") from exc
        n = len(b)
        if n > MAX_UINT32: raise OverflowError("String exceeds uint32 length")
        if n <= 31: out.append(0xA0 | n)
        elif n <= 0xFF: out.extend(struct.pack(">BB", 0xD9, n))
        elif n <= 0xFFFF: out.extend(struct.pack(">BH", 0xDA, n))
        else: out.extend(struct.pack(">BI", 0xDB, n))
        out.extend(b)
    elif isinstance(obj, (bytes, bytearray)):
        n = len(obj)
        if n > MAX_UINT32: raise OverflowError("Bytes exceed uint32 length")
        if n <= 0xFF: out.extend(struct.pack(">BB", 0xC4, n))
        elif n <= 0xFFFF: out.extend(struct.pack(">BH", 0xC5, n))
        else: out.extend(struct.pack(">BI", 0xC6, n))
        out.extend(obj)
    elif isinstance(obj, (list, tuple)):
        n = len(obj)
        if n > MAX_UINT32: raise OverflowError("Array exceeds uint32 length")
        if n <= 15: out.append(0x90 | n)
        elif n <= 0xFFFF: out.extend(struct.pack(">BH", 0xDC, n))
        else: out.extend(struct.pack(">BI", 0xDD, n))
        for item in obj:
            _pack(item, out, use_float32, depth + 1, max_depth)
    elif isinstance(obj, dict):
        n = len(obj)
        if n > MAX_UINT32: raise OverflowError("Map exceeds uint32 length")
        if n <= 15: out.append(0x80 | n)
        elif n <= 0xFFFF: out.extend(struct.pack(">BH", 0xDE, n))
        else: out.extend(struct.pack(">BI", 0xDF, n))
        for k, v in obj.items():
            _pack(k, out, use_float32, depth + 1, max_depth)
            _pack(v, out, use_float32, depth + 1, max_depth)
    elif isinstance(obj, Timestamp):
        _pack(encode_timestamp(obj), out, use_float32, depth, max_depth)
    elif isinstance(obj, ExtType):
        if not (-128 <= obj.code <= 127):
            raise ValueError("Ext type code must fit int8")
        n = len(obj.data)
        if n > MAX_UINT32: raise OverflowError("Ext exceeds uint32 length")
        fixed = {1: 0xD4, 2: 0xD5, 4: 0xD6, 8: 0xD7, 16: 0xD8}
        if n in fixed: out.extend(struct.pack(">Bb", fixed[n], obj.code))
        elif n <= 0xFF: out.extend(struct.pack(">BBb", 0xC7, n, obj.code))
        elif n <= 0xFFFF: out.extend(struct.pack(">BHb", 0xC8, n, obj.code))
        else: out.extend(struct.pack(">BIb", 0xC9, n, obj.code))
        out.extend(obj.data)
    else:
        raise TypeError(f"Unsupported type: {type(obj).__name__}")

def loads(data: bytes, decode_timestamps=True, strict=False, max_depth=64):
    val, pos = _unpack(data, 0, decode_timestamps, strict, 0, max_depth)
    if pos != len(data):
        raise ValueError(f"Trailing bytes after MessagePack value: {len(data) - pos}")
    return val

def _read(data, pos, n):
    if pos + n > len(data):
        raise ValueError("Truncated MessagePack stream")
    return data[pos:pos + n], pos + n

def _decode_utf8(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Invalid UTF-8 in MessagePack string: {exc}") from exc

def _unpack(data: bytes, pos: int, decode_ts: bool, strict: bool, depth: int, max_depth: int):
    if depth > max_depth:
        raise ValueError("Maximum nesting depth exceeded")
    b_arr, pos = _read(data, pos, 1)
    b = b_arr[0]
    if b <= 0x7F: return b, pos
    if b >= 0xE0: return b - 256, pos
    if 0x80 <= b <= 0x8F: return _unpack_map(data, pos, b & 0x0F, decode_ts, strict, depth + 1, max_depth)
    if 0x90 <= b <= 0x9F: return _unpack_array(data, pos, b & 0x0F, decode_ts, strict, depth + 1, max_depth)
    if 0xA0 <= b <= 0xBF:
        raw, pos = _read(data, pos, b & 0x1F)
        return _decode_utf8(raw), pos
    if b == 0xC0: return None, pos
    if b == 0xC1: raise ValueError("Reserved MessagePack byte 0xC1")
    if b == 0xC2: return False, pos
    if b == 0xC3: return True, pos
    if b in (0xC4, 0xC5, 0xC6):
        fmt = {0xC4: ">B", 0xC5: ">H", 0xC6: ">I"}[b]
        hdr, pos = _read(data, pos, struct.calcsize(fmt))
        n = struct.unpack(fmt, hdr)[0]
        raw, pos = _read(data, pos, n)
        return raw, pos
    if b in (0xC7, 0xC8, 0xC9):
        fmt = {0xC7: ">Bb", 0xC8: ">Hb", 0xC9: ">Ib"}[b]
        hdr, pos = _read(data, pos, struct.calcsize(fmt))
        n, code = struct.unpack(fmt, hdr)
        raw, pos = _read(data, pos, n)
        ext = ExtType(code, raw)
        return (decode_timestamp(ext) if (decode_ts and code == -1) else ext), pos
    if b == 0xCA:
        raw, pos = _read(data, pos, 4)
        return struct.unpack(">f", raw)[0], pos
    if b == 0xCB:
        raw, pos = _read(data, pos, 8)
        return struct.unpack(">d", raw)[0], pos
    if b in (0xCC, 0xCD, 0xCE, 0xCF, 0xD0, 0xD1, 0xD2, 0xD3):
        fmt = {0xCC: ">B", 0xCD: ">H", 0xCE: ">I", 0xCF: ">Q", 0xD0: ">b", 0xD1: ">h", 0xD2: ">i", 0xD3: ">q"}[b]
        raw, pos = _read(data, pos, struct.calcsize(fmt))
        val = struct.unpack(fmt, raw)[0]
        if strict and ((b == 0xCC and val <= 0x7F) or (b == 0xD0 and -32 <= val <= 0x7F)):
            raise ValueError("Non-canonical integer encoding in strict mode")
        return val, pos
    if b in (0xD4, 0xD5, 0xD6, 0xD7, 0xD8):
        n = {0xD4: 1, 0xD5: 2, 0xD6: 4, 0xD7: 8, 0xD8: 16}[b]
        hdr, pos = _read(data, pos, 1)
        code = struct.unpack(">b", hdr)[0]
        raw, pos = _read(data, pos, n)
        ext = ExtType(code, raw)
        return (decode_timestamp(ext) if (decode_ts and code == -1) else ext), pos
    if b in (0xD9, 0xDA, 0xDB):
        fmt = {0xD9: ">B", 0xDA: ">H", 0xDB: ">I"}[b]
        hdr, pos = _read(data, pos, struct.calcsize(fmt))
        n = struct.unpack(fmt, hdr)[0]
        raw, pos = _read(data, pos, n)
        return _decode_utf8(raw), pos
    if b in (0xDC, 0xDD):
        fmt = ">H" if b == 0xDC else ">I"
        hdr, pos = _read(data, pos, struct.calcsize(fmt))
        return _unpack_array(data, pos, struct.unpack(fmt, hdr)[0], decode_ts, strict, depth + 1, max_depth)
    if b in (0xDE, 0xDF):
        fmt = ">H" if b == 0xDE else ">I"
        hdr, pos = _read(data, pos, struct.calcsize(fmt))
        return _unpack_map(data, pos, struct.unpack(fmt, hdr)[0], decode_ts, strict, depth + 1, max_depth)
    raise ValueError(f"Unhandled byte 0x{b:02x}")

def _unpack_array(data, pos, n, decode_ts, strict, depth, max_depth):
    arr = []
    for _ in range(n):
        v, pos = _unpack(data, pos, decode_ts, strict, depth, max_depth)
        arr.append(v)
    return arr, pos

def _unpack_map(data, pos, n, decode_ts, strict, depth, max_depth):
    mp = {}
    seen_typed = set()
    for _ in range(n):
        k, pos = _unpack(data, pos, decode_ts, strict, depth, max_depth)
        v, pos = _unpack(data, pos, decode_ts, strict, depth, max_depth)
        try:
            tk = (type(k), k)
        except TypeError as exc:
            raise ValueError(f"Unhashable map key: {type(k).__name__}") from exc
        if strict and (tk in seen_typed or k in mp):
            raise ValueError(f"Duplicate or colliding map key in strict mode: {k!r}")
        seen_typed.add(tk)
        mp[k] = v
    return mp, pos
