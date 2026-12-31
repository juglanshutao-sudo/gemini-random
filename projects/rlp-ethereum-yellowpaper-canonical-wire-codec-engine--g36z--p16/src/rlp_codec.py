from typing import Any, List, Tuple, Union

RLPItem = Union[bytes, List["RLPItem"]]

class RLPDecodeError(ValueError):
    pass

def _encode_length(length: int, offset: int) -> bytes:
    if length < 56:
        return bytes([offset + length])
    blen = length.to_bytes((length.bit_length() + 7) // 8, "big")
    return bytes([offset + 55 + len(blen)]) + blen

def encode_int(n: int) -> bytes:
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("RLP integers must be non-negative int")
    if n == 0:
        return b""
    return n.to_bytes((n.bit_length() + 7) // 8, "big")

def decode_int(b: bytes) -> int:
    if not isinstance(b, (bytes, bytearray, memoryview)):
        raise TypeError("Expected bytes-like object")
    b = bytes(b)
    if len(b) > 0 and b[0] == 0:
        raise RLPDecodeError("Non-canonical integer with leading zero byte")
    return int.from_bytes(b, "big")

def encode(item: Any) -> bytes:
    if isinstance(item, int) and not isinstance(item, bool):
        item = encode_int(item)
    if isinstance(item, (bytes, bytearray, memoryview)):
        b = bytes(item)
        if len(b) == 1 and b[0] < 0x80:
            return b
        return _encode_length(len(b), 0x80) + b
    if isinstance(item, (list, tuple)):
        payload = b"".join(encode(el) for el in item)
        return _encode_length(len(payload), 0xC0) + payload
    raise TypeError(f"Unsupported RLP type: {type(item).__name__}")

def _decode_at(data: bytes, pos: int, depth: int = 0) -> Tuple[RLPItem, int]:
    if depth >= 64:
        raise RLPDecodeError("Maximum RLP nesting depth (64) exceeded")
    if pos >= len(data):
        raise RLPDecodeError("Unexpected EOF")
    prefix = data[pos]
    if prefix < 0x80:
        return bytes([prefix]), pos + 1
    if prefix <= 0xB7:
        slen = prefix - 0x80
        end = pos + 1 + slen
        if end > len(data):
            raise RLPDecodeError("Truncated short string")
        payload = data[pos + 1 : end]
        if slen == 1 and payload[0] < 0x80:
            raise RLPDecodeError("Non-canonical single-byte string encoding")
        return payload, end
    if prefix <= 0xBF:
        llen = prefix - 0xB7
        if pos + 1 + llen > len(data):
            raise RLPDecodeError("Truncated string length")
        len_bytes = data[pos + 1 : pos + 1 + llen]
        if len_bytes[0] == 0:
            raise RLPDecodeError("Non-canonical string length with leading zero")
        slen = int.from_bytes(len_bytes, "big")
        if slen < 56:
            raise RLPDecodeError("Non-canonical long length for short string")
        end = pos + 1 + llen + slen
        if end > len(data):
            raise RLPDecodeError("Truncated long string")
        return data[pos + 1 + llen : end], end
    if prefix <= 0xF7:
        plen = prefix - 0xC0
        end = pos + 1 + plen
        if end > len(data):
            raise RLPDecodeError("Truncated short list")
        items = []
        cur = pos + 1
        while cur < end:
            el, cur = _decode_at(data, cur, depth + 1)
            items.append(el)
        return items, end
    llen = prefix - 0xF7
    if pos + 1 + llen > len(data):
        raise RLPDecodeError("Truncated list length")
    len_bytes = data[pos + 1 : pos + 1 + llen]
    if len_bytes[0] == 0:
        raise RLPDecodeError("Non-canonical list length with leading zero")
    plen = int.from_bytes(len_bytes, "big")
    if plen < 56:
        raise RLPDecodeError("Non-canonical long length for short list")
    end = pos + 1 + llen + plen
    if end > len(data):
        raise RLPDecodeError("Truncated long list")
    items = []
    cur = pos + 1 + llen
    while cur < end:
        el, cur = _decode_at(data, cur, depth + 1)
        items.append(el)
    return items, end

def decode(data: Union[bytes, bytearray, memoryview]) -> RLPItem:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError(f"Expected bytes-like object, got {type(data).__name__}")
    raw = bytes(data)
    if not raw:
        raise RLPDecodeError("Empty RLP payload")
    item, end = _decode_at(raw, 0, 0)
    if end != len(raw):
        raise RLPDecodeError("Trailing garbage bytes after RLP item")
    return item
