"""RFC 5389 STUN binary wire protocol encoder/decoder (V2 Hardened).

Supports MAPPED-ADDRESS, XOR-MAPPED-ADDRESS (IPv4 & IPv6), SOFTWARE, USERNAME,
ERROR-CODE, MESSAGE-INTEGRITY (HMAC-SHA1), FINGERPRINT (CRC-32 XOR 0x5354554e),
unknown comprehension-required attribute detection, and strict padding/ordering checks.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import hashlib
import hmac
import ipaddress
import struct
import zlib
from typing import Any, Dict, List, Optional, Tuple

MAGIC_COOKIE = 0x2112A442
FINGERPRINT_XOR = 0x5354554E

BINDING_REQUEST = 0x0001
BINDING_RESPONSE = 0x0101
BINDING_ERROR = 0x0111

ATTR_MAPPED_ADDRESS = 0x0001
ATTR_USERNAME = 0x0006
ATTR_MESSAGE_INTEGRITY = 0x0008
ATTR_ERROR_CODE = 0x0009
ATTR_UNKNOWN_ATTRIBUTES = 0x000A
ATTR_REALM = 0x0014
ATTR_NONCE = 0x0015
ATTR_XOR_MAPPED_ADDRESS = 0x0020
ATTR_SOFTWARE = 0x8022
ATTR_ALTERNATE_SERVER = 0x8023
ATTR_FINGERPRINT = 0x8028

KNOWN_ATTRIBUTES = {
    ATTR_MAPPED_ADDRESS, ATTR_USERNAME, ATTR_MESSAGE_INTEGRITY, ATTR_ERROR_CODE,
    ATTR_UNKNOWN_ATTRIBUTES, ATTR_REALM, ATTR_NONCE, ATTR_XOR_MAPPED_ADDRESS,
    ATTR_SOFTWARE, ATTR_ALTERNATE_SERVER, ATTR_FINGERPRINT,
}


@dataclass
class StunAttribute:
    attr_type: int
    value: bytes


@dataclass
class StunMessage:
    msg_type: int
    tx_id: bytes
    attributes: List[StunAttribute] = field(default_factory=list)


def _validate_port(port: int) -> None:
    if isinstance(port, bool) or not isinstance(port, int) or not (0 <= port <= 65535):
        raise ValueError(f"Port must be in 0..65535, got {port}")


def encode_mapped_address(ip: str, port: int) -> bytes:
    _validate_port(port)
    addr = ipaddress.ip_address(ip)
    family = 0x01 if isinstance(addr, ipaddress.IPv4Address) else 0x02
    return struct.pack("!BBH", 0, family, port) + addr.packed


def decode_mapped_address(val: bytes) -> Tuple[str, int]:
    if len(val) < 8:
        raise ValueError("MAPPED-ADDRESS too short")
    _, family, port = struct.unpack("!BBH", val[:4])
    if family == 0x01 and len(val) == 8:
        return str(ipaddress.IPv4Address(val[4:8])), port
    if family == 0x02 and len(val) == 20:
        return str(ipaddress.IPv6Address(val[4:20])), port
    raise ValueError(f"Invalid MAPPED-ADDRESS family={family} len={len(val)}")


def encode_xor_mapped_address(ip: str, port: int, tx_id: bytes) -> bytes:
    if len(tx_id) != 12:
        raise ValueError("tx_id must be 12 bytes")
    _validate_port(port)
    addr = ipaddress.ip_address(ip)
    xport = port ^ (MAGIC_COOKIE >> 16)
    if isinstance(addr, ipaddress.IPv4Address):
        family = 0x01
        raw = addr.packed
        cookie_bytes = struct.pack("!I", MAGIC_COOKIE)
        xip = bytes(a ^ b for a, b in zip(raw, cookie_bytes))
    else:
        family = 0x02
        raw = addr.packed
        mask = struct.pack("!I", MAGIC_COOKIE) + tx_id
        xip = bytes(a ^ b for a, b in zip(raw, mask))
    return struct.pack("!BBH", 0, family, xport) + xip


def decode_xor_mapped_address(val: bytes, tx_id: bytes) -> Tuple[str, int]:
    if len(val) < 8:
        raise ValueError("XOR-MAPPED-ADDRESS too short")
    _, family, xport = struct.unpack("!BBH", val[:4])
    port = xport ^ (MAGIC_COOKIE >> 16)
    if family == 0x01:
        if len(val) != 8:
            raise ValueError("Invalid IPv4 XOR-MAPPED-ADDRESS length")
        cookie_bytes = struct.pack("!I", MAGIC_COOKIE)
        raw = bytes(a ^ b for a, b in zip(val[4:8], cookie_bytes))
        return str(ipaddress.IPv4Address(raw)), port
    if family == 0x02:
        if len(val) != 20:
            raise ValueError("Invalid IPv6 XOR-MAPPED-ADDRESS length")
        mask = struct.pack("!I", MAGIC_COOKIE) + tx_id
        raw = bytes(a ^ b for a, b in zip(val[4:20], mask))
        return str(ipaddress.IPv6Address(raw)), port
    raise ValueError(f"Unsupported address family: {family}")


def encode_error_code(code: int, reason: str) -> bytes:
    if not (300 <= code <= 699):
        raise ValueError("STUN error code must be 300..699")
    reason_b = reason.encode("utf-8")
    if len(reason_b) > 763:
        raise ValueError("RFC 5389 reason phrase must be <= 763 UTF-8 bytes")
    cls = code // 100
    num = code % 100
    return struct.pack("!HBB", 0, cls, num) + reason_b


def decode_error_code(val: bytes) -> Tuple[int, str]:
    if len(val) < 4:
        raise ValueError("ERROR-CODE too short")
    resv, cls, num = struct.unpack("!HBB", val[:4])
    if resv != 0 or not (3 <= cls <= 6) or not (0 <= num <= 99):
        raise ValueError(f"Invalid ERROR-CODE fields: resv={resv} cls={cls} num={num}")
    return cls * 100 + num, val[4:].decode("utf-8", errors="replace")


def _pack_attr(attr_type: int, value: bytes) -> bytes:
    pad = (4 - (len(value) % 4)) % 4
    return struct.pack("!HH", attr_type, len(value)) + value + (b"\x00" * pad)


def encode_message(msg: StunMessage, integrity_key: Optional[bytes] = None, add_fingerprint: bool = False) -> bytes:
    if len(msg.tx_id) != 12:
        raise ValueError("Transaction ID must be 12 bytes")
    if msg.msg_type & 0xC000:
        raise ValueError("Top two bits of STUN message type must be zero")
    for a in msg.attributes:
        if integrity_key is not None and a.attr_type == ATTR_MESSAGE_INTEGRITY:
            raise ValueError("Do not pre-include MESSAGE-INTEGRITY when integrity_key is supplied")
        if add_fingerprint and a.attr_type == ATTR_FINGERPRINT:
            raise ValueError("Do not pre-include FINGERPRINT when add_fingerprint=True")

    body = b"".join(_pack_attr(a.attr_type, a.value) for a in msg.attributes)

    if integrity_key is not None:
        hdr_mi = struct.pack("!HHI12s", msg.msg_type, len(body) + 24, MAGIC_COOKIE, msg.tx_id)
        digest = hmac.new(integrity_key, hdr_mi + body, hashlib.sha1).digest()
        body += _pack_attr(ATTR_MESSAGE_INTEGRITY, digest)

    if add_fingerprint:
        hdr_fp = struct.pack("!HHI12s", msg.msg_type, len(body) + 8, MAGIC_COOKIE, msg.tx_id)
        crc = (zlib.crc32(hdr_fp + body) & 0xFFFFFFFF) ^ FINGERPRINT_XOR
        body += _pack_attr(ATTR_FINGERPRINT, struct.pack("!I", crc))

    hdr = struct.pack("!HHI12s", msg.msg_type, len(body), MAGIC_COOKIE, msg.tx_id)
    return hdr + body


def decode_message(
    data: bytes, integrity_key: Optional[bytes] = None, strict: bool = True
) -> Tuple[StunMessage, Dict[str, Any]]:
    if len(data) < 20:
        raise ValueError("STUN packet shorter than 20-byte header")
    msg_type, msg_len, cookie, tx_id = struct.unpack("!HHI12s", data[:20])
    if msg_type & 0xC000:
        raise ValueError("Top two bits must be zero per RFC 5389")
    if cookie != MAGIC_COOKIE:
        raise ValueError(f"Invalid magic cookie: 0x{cookie:08x}")
    if msg_len % 4 != 0 or 20 + msg_len != len(data):
        raise ValueError("Invalid STUN payload length")

    attrs: List[StunAttribute] = []
    unknown_cr: List[int] = []
    checks: Dict[str, Any] = {
        "fingerprint_valid": None,
        "integrity_valid": None,
        "unknown_comprehension_required": unknown_cr,
    }
    pos = 20
    seen_mi = False
    seen_fp = False
    while pos < len(data):
        if pos + 4 > len(data):
            raise ValueError("Truncated STUN attribute header")
        atype, alen = struct.unpack("!HH", data[pos:pos + 4])
        vstart = pos + 4
        vend = vstart + alen
        if vend > len(data):
            raise ValueError("Truncated STUN attribute value")
        val = data[vstart:vend]
        pad = (4 - (alen % 4)) % 4
        next_pos = vend + pad
        if strict and pad > 0 and any(b != 0 for b in data[vend:next_pos]):
            raise ValueError("Non-zero TLV padding bytes in strict mode")
        if seen_fp and strict:
            raise ValueError("FINGERPRINT must be the final attribute per RFC 5389 §15.5")

        if atype < 0x8000 and atype not in KNOWN_ATTRIBUTES:
            unknown_cr.append(atype)

        if atype == ATTR_FINGERPRINT:
            seen_fp = True
            if len(val) == 4:
                expected = (zlib.crc32(data[:pos]) & 0xFFFFFFFF) ^ FINGERPRINT_XOR
                actual = struct.unpack("!I", val)[0]
                checks["fingerprint_valid"] = (actual == expected)
        elif atype == ATTR_MESSAGE_INTEGRITY:
            if seen_mi and strict:
                raise ValueError("Duplicate MESSAGE-INTEGRITY attribute")
            seen_mi = True
            if len(val) == 20 and integrity_key is not None:
                mi_len = (next_pos - 20)
                hdr_mi = struct.pack("!HHI12s", msg_type, mi_len, MAGIC_COOKIE, tx_id)
                expected = hmac.new(integrity_key, hdr_mi + data[20:pos], hashlib.sha1).digest()
                checks["integrity_valid"] = hmac.compare_digest(val, expected)

        attrs.append(StunAttribute(atype, val))
        pos = next_pos

    return StunMessage(msg_type, tx_id, attrs), checks
