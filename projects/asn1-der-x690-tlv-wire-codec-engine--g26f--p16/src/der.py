"""Strict ITU-T X.690 ASN.1 DER (Distinguished Encoding Rules) encoder & decoder."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, List, Tuple

TAG_BOOLEAN = 0x01
TAG_INTEGER = 0x02
TAG_BIT_STRING = 0x03
TAG_OCTET_STRING = 0x04
TAG_NULL = 0x05
TAG_OID = 0x06
TAG_UTF8_STRING = 0x0C
TAG_SEQUENCE = 0x30
TAG_SET = 0x31


class DERError(ValueError):
    """Raised on malformed or non-canonical BER/DER input."""


@dataclass(frozen=True)
class OID:
    arcs: Tuple[int, ...]

    def __str__(self) -> str:
        return ".".join(str(a) for a in self.arcs)


@dataclass(frozen=True)
class BitString:
    data: bytes
    unused_bits: int = 0


def encode_length(n: int) -> bytes:
    if n < 0:
        raise DERError("Negative length")
    if n < 0x80:
        return bytes([n])
    length_bytes = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(length_bytes)]) + length_bytes


def decode_length(buf: bytes, offset: int) -> Tuple[int, int]:
    if offset >= len(buf):
        raise DERError("Truncated length")
    first = buf[offset]
    offset += 1
    if first == 0x80:
        raise DERError("Indefinite length forbidden in DER")
    if first == 0xFF:
        raise DERError("Reserved length byte 0xFF")
    if first < 0x80:
        return first, offset
    num_octets = first & 0x7F
    if offset + num_octets > len(buf):
        raise DERError("Truncated long-form length")
    raw = buf[offset : offset + num_octets]
    if raw[0] == 0x00:
        raise DERError("Non-minimal length encoding (leading zero)")
    val = int.from_bytes(raw, "big")
    if val < 0x80:
        raise DERError("Non-minimal long-form length for value < 128")
    return val, offset + num_octets


def encode_integer(val: int) -> bytes:
    if val == 0:
        body = b"\x00"
    else:
        # Compute minimal two's-complement byte length
        nbytes = 1
        while True:
            try:
                body = val.to_bytes(nbytes, "big", signed=True)
                break
            except OverflowError:
                nbytes += 1
    return bytes([TAG_INTEGER]) + encode_length(len(body)) + body


def decode_integer(body: bytes) -> int:
    if not body:
        raise DERError("Empty INTEGER body")
    if len(body) > 1:
        if body[0] == 0x00 and (body[1] & 0x80) == 0:
            raise DERError("Non-minimal positive INTEGER (redundant leading 0x00)")
        if body[0] == 0xFF and (body[1] & 0x80) != 0:
            raise DERError("Non-minimal negative INTEGER (redundant leading 0xFF)")
    return int.from_bytes(body, "big", signed=True)


def _encode_base128(val: int) -> bytes:
    if val < 0:
        raise DERError("Negative OID arc")
    out = [val & 0x7F]
    val >>= 7
    while val:
        out.append((val & 0x7F) | 0x80)
        val >>= 7
    out.reverse()
    return bytes(out)


def encode_oid(oid: OID) -> bytes:
    if len(oid.arcs) < 2:
        raise DERError("OID must have at least 2 arcs")
    a0, a1 = oid.arcs[0], oid.arcs[1]
    if a0 not in (0, 1, 2):
        raise DERError("First OID arc must be 0, 1, or 2")
    if a1 < 0:
        raise DERError('Negative OID arc')
    if a0 in (0, 1) and a1 >= 40:
        raise DERError('Second OID arc must be < 40 when first arc is 0 or 1')
    chunks = [_encode_base128(40 * a0 + a1)]
    for arc in oid.arcs[2:]:
        chunks.append(_encode_base128(arc))
    body = b"".join(chunks)
    return bytes([TAG_OID]) + encode_length(len(body)) + body


def decode_oid(body: bytes) -> OID:
    if not body:
        raise DERError("Empty OID")
    vals: List[int] = []
    i = 0
    while i < len(body):
        if body[i] == 0x80:
            raise DERError("Non-minimal OID subidentifier (leading 0x80)")
        v = 0
        while True:
            if i >= len(body):
                raise DERError("Truncated OID subidentifier")
            b = body[i]
            i += 1
            v = (v << 7) | (b & 0x7F)
            if (b & 0x80) == 0:
                break
        vals.append(v)
    first = vals[0]
    if first < 40:
        arcs = [0, first] + vals[1:]
    elif first < 80:
        arcs = [1, first - 40] + vals[1:]
    else:
        arcs = [2, first - 80] + vals[1:]
    return OID(tuple(arcs))


def encode_der(value: Any) -> bytes:
    if value is None:
        return bytes([TAG_NULL, 0x00])
    if isinstance(value, bool):
        return bytes([TAG_BOOLEAN, 0x01, 0xFF if value else 0x00])
    if isinstance(value, int):
        return encode_integer(value)
    if isinstance(value, bytes):
        return bytes([TAG_OCTET_STRING]) + encode_length(len(value)) + value
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return bytes([TAG_UTF8_STRING]) + encode_length(len(raw)) + raw
    if isinstance(value, OID):
        return encode_oid(value)
    if isinstance(value, BitString):
        if not (0 <= value.unused_bits <= 7):
            raise DERError("unused_bits must be 0..7")
        if not value.data and value.unused_bits != 0:
            raise DERError("Empty BIT STRING must have 0 unused bits")
        if value.data and value.unused_bits > 0 and (value.data[-1] & ((1 << value.unused_bits) - 1)) != 0:
            raise DERError("Unused bits in DER BIT STRING must be zero")
        body = bytes([value.unused_bits]) + value.data
        return bytes([TAG_BIT_STRING]) + encode_length(len(body)) + body
    if isinstance(value, list):
        body = b"".join(encode_der(item) for item in value)
        return bytes([TAG_SEQUENCE]) + encode_length(len(body)) + body
    if isinstance(value, set) or isinstance(value, frozenset):
        # DER SET canonical ordering: sort by encoded bytes lexicographically!
        encoded_items = sorted(encode_der(item) for item in value)
        body = b"".join(encoded_items)
        return bytes([TAG_SET]) + encode_length(len(body)) + body
    raise DERError(f"Unsupported type: {type(value).__name__}")


def _decode_tlv(buf: bytes, offset: int) -> Tuple[Any, int]:
    if offset >= len(buf):
        raise DERError("Unexpected EOF")
    tag = buf[offset]
    if (tag & 0x1F) == 0x1F:
        raise DERError('High-tag-number form (>= 31) is not supported')
    offset += 1
    length, offset = decode_length(buf, offset)
    end = offset + length
    if end > len(buf):
        raise DERError("Truncated TLV value")
    body = buf[offset:end]

    if tag == TAG_NULL:
        if length != 0:
            raise DERError("NULL must have length 0")
        return None, end
    if tag == TAG_BOOLEAN:
        if length != 1 or body[0] not in (0x00, 0xFF):
            raise DERError("DER BOOLEAN must be 1 byte of 0x00 or 0xFF")
        return body[0] == 0xFF, end
    if tag == TAG_INTEGER:
        return decode_integer(body), end
    if tag == TAG_OCTET_STRING:
        return body, end
    if tag == TAG_UTF8_STRING:
        try:
            return body.decode("utf-8"), end
        except UnicodeDecodeError as exc:
            raise DERError("Invalid UTF-8") from exc
    if tag == TAG_OID:
        return decode_oid(body), end
    if tag == TAG_BIT_STRING:
        if not body:
            raise DERError("Empty BIT STRING")
        unused = body[0]
        data = body[1:]
        if unused > 7 or (not data and unused != 0):
            raise DERError("Invalid BIT STRING unused_bits")
        if data and unused > 0 and (data[-1] & ((1 << unused) - 1)) != 0:
            raise DERError("Non-zero unused bits in DER BIT STRING")
        return BitString(data=data, unused_bits=unused), end
    if tag == TAG_SEQUENCE:
        items = []
        pos = 0
        while pos < len(body):
            item, pos = _decode_tlv(body, pos)
            items.append(item)
        return items, end
    if tag == TAG_SET:
        items = []
        raw_slices = []
        pos = 0
        while pos < len(body):
            start_pos = pos
            item, pos = _decode_tlv(body, pos)
            raw_slices.append(body[start_pos:pos])
            items.append(item)
        if raw_slices != sorted(raw_slices):
            raise DERError('DER SET elements not in canonical lexicographical order')
        if len(set(raw_slices)) != len(raw_slices):
            raise DERError('Duplicate elements in DER SET')
        try:
            return frozenset(items), end
        except TypeError:
            return tuple(items), end
    raise DERError(f"Unsupported tag: 0x{tag:02x}")


def decode_der(buf: bytes) -> Any:
    val, end = _decode_tlv(buf, 0)
    if end != len(buf):
        raise DERError(f"Trailing bytes after DER object: {len(buf) - end}")
    return val
