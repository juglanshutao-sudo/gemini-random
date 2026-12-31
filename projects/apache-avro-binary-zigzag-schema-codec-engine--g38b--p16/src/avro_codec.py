import struct


def _enc_zigzag(n: int, bits: int) -> bytes:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("Avro int/long requires int, not bool")
    lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    if not (lo <= n <= hi):
        raise ValueError(f"Value {n} out of signed {bits}-bit range")
    u = ((n << 1) ^ (n >> (bits - 1))) & ((1 << bits) - 1)
    out = bytearray()
    while u >= 0x80:
        out.append((u & 0x7F) | 0x80)
        u >>= 7
    out.append(u)
    return bytes(out)


def _dec_zigzag(buf: bytes, pos: int, bits: int) -> tuple[int, int]:
    max_bytes = 5 if bits == 32 else 10
    shift = 0
    u = 0
    for i in range(max_bytes):
        if pos >= len(buf):
            raise ValueError("Truncated Avro varint")
        b = buf[pos]
        pos += 1
        u |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            if i > 0 and b == 0:
                raise ValueError("Non-canonical overlong Avro varint")
            if u >= (1 << bits):
                raise ValueError("Varint overflow")
            val = (u >> 1) ^ -(u & 1)
            return val, pos
        shift += 7
    raise ValueError("Avro varint exceeds max length")


def encode_avro(schema, value) -> bytes:
    if isinstance(schema, str):
        if schema == "null":
            if value is not None:
                raise TypeError("Expected None for null")
            return b""
        if schema == "boolean":
            if not isinstance(value, bool):
                raise TypeError("Expected bool")
            return b"\x01" if value else b"\x00"
        if schema == "int":
            return _enc_zigzag(value, 32)
        if schema == "long":
            return _enc_zigzag(value, 64)
        if schema == "float":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError("Expected numeric int/float for Avro float")
            return struct.pack("<f", float(value))
        if schema == "double":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError("Expected numeric int/float for Avro double")
            return struct.pack("<d", float(value))
        if schema == "bytes":
            if not isinstance(value, (bytes, bytearray)):
                raise TypeError("Expected bytes")
            return _enc_zigzag(len(value), 64) + bytes(value)
        if schema == "string":
            if not isinstance(value, str):
                raise TypeError("Expected str")
            raw = value.encode("utf-8")
            return _enc_zigzag(len(raw), 64) + raw
        raise ValueError(f"Unknown primitive schema: {schema}")

    if isinstance(schema, list):
        for idx, branch in enumerate(schema):
            try:
                return _enc_zigzag(idx, 64) + encode_avro(branch, value)
            except (TypeError, ValueError):
                continue
        raise TypeError(f"Value {value!r} matches no union branch in {schema}")

    if isinstance(schema, dict):
        t = schema.get("type")
        if t == "record":
            if not isinstance(value, dict):
                raise TypeError("Expected dict for record")
            out = bytearray()
            for field in schema["fields"]:
                fname = field["name"]
                if fname not in value:
                    raise ValueError(f"Missing required record field: {fname}")
                out.extend(encode_avro(field["type"], value[fname]))
            return bytes(out)
        if t == "array":
            if not isinstance(value, list):
                raise TypeError("Expected list for array")
            if not value:
                return _enc_zigzag(0, 64)
            out = bytearray(_enc_zigzag(len(value), 64))
            for item in value:
                out.extend(encode_avro(schema["items"], item))
            out.extend(_enc_zigzag(0, 64))
            return bytes(out)
        if t == "map":
            if not isinstance(value, dict):
                raise TypeError("Expected dict for map")
            if not value:
                return _enc_zigzag(0, 64)
            out = bytearray(_enc_zigzag(len(value), 64))
            for k, v in value.items():
                out.extend(encode_avro("string", k))
                out.extend(encode_avro(schema["values"], v))
            out.extend(_enc_zigzag(0, 64))
            return bytes(out)
    raise ValueError(f"Unsupported schema: {schema}")


def decode_avro(schema, buf: bytes, pos: int = 0):
    if pos < 0 or pos > len(buf):
        raise ValueError("Invalid starting position")
    val, new_pos = _decode_at(schema, buf, pos)
    if new_pos != len(buf):
        raise ValueError("Trailing bytes after Avro payload")
    return val


def _decode_at(schema, buf: bytes, pos: int):
    if isinstance(schema, str):
        if schema == "null":
            return None, pos
        if schema == "boolean":
            if pos >= len(buf) or buf[pos] not in (0, 1):
                raise ValueError("Invalid boolean byte")
            return bool(buf[pos]), pos + 1
        if schema == "int":
            return _dec_zigzag(buf, pos, 32)
        if schema == "long":
            return _dec_zigzag(buf, pos, 64)
        if schema == "float":
            if pos + 4 > len(buf):
                raise ValueError("Truncated float")
            return struct.unpack("<f", buf[pos:pos + 4])[0], pos + 4
        if schema == "double":
            if pos + 8 > len(buf):
                raise ValueError("Truncated double")
            return struct.unpack("<d", buf[pos:pos + 8])[0], pos + 8
        if schema == "bytes":
            ln, pos = _dec_zigzag(buf, pos, 64)
            if ln < 0 or pos + ln > len(buf):
                raise ValueError("Truncated bytes")
            return buf[pos:pos + ln], pos + ln
        if schema == "string":
            ln, pos = _dec_zigzag(buf, pos, 64)
            if ln < 0 or pos + ln > len(buf):
                raise ValueError("Truncated string")
            try:
                return buf[pos:pos + ln].decode("utf-8"), pos + ln
            except UnicodeDecodeError as exc:
                raise ValueError("Invalid UTF-8 in Avro string") from exc
        raise ValueError(f"Unknown primitive schema: {schema}")

    if isinstance(schema, list):
        idx, pos = _dec_zigzag(buf, pos, 64)
        if not (0 <= idx < len(schema)):
            raise ValueError("Union index out of bounds")
        return _decode_at(schema[idx], buf, pos)

    if isinstance(schema, dict):
        t = schema.get("type")
        if t == "record":
            res = {}
            for field in schema["fields"]:
                res[field["name"]], pos = _decode_at(field["type"], buf, pos)
            return res, pos
        if t == "array":
            items = []
            while True:
                cnt, pos = _dec_zigzag(buf, pos, 64)
                if cnt == 0:
                    break
                if cnt == -(1 << 63):
                    raise ValueError("Invalid INT64_MIN block count")
                if cnt < 0:
                    cnt = -cnt
                    block_bytes, pos = _dec_zigzag(buf, pos, 64)
                    if block_bytes < 0 or pos + block_bytes > len(buf):
                        raise ValueError("Invalid Avro array block byte size")
                if cnt > len(buf) - pos:
                    raise ValueError("Avro array count exceeds remaining buffer")
                for _ in range(cnt):
                    v, pos = _decode_at(schema["items"], buf, pos)
                    items.append(v)
            return items, pos
        if t == "map":
            mp = {}
            while True:
                cnt, pos = _dec_zigzag(buf, pos, 64)
                if cnt == 0:
                    break
                if cnt == -(1 << 63):
                    raise ValueError("Invalid INT64_MIN block count")
                if cnt < 0:
                    cnt = -cnt
                    block_bytes, pos = _dec_zigzag(buf, pos, 64)
                    if block_bytes < 0 or pos + block_bytes > len(buf):
                        raise ValueError("Invalid Avro map block byte size")
                if cnt > len(buf) - pos:
                    raise ValueError("Avro map count exceeds remaining buffer")
                for _ in range(cnt):
                    k, pos = _decode_at("string", buf, pos)
                    v, pos = _decode_at(schema["values"], buf, pos)
                    mp[k] = v
            return mp, pos
    raise ValueError(f"Unsupported schema: {schema}")
