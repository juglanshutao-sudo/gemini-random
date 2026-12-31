from dataclasses import dataclass, field
import struct
from typing import Dict, List, Optional, Set, Tuple


def encode_varint(val: int) -> bytes:
    if val < 0 or val > 268_435_455:
        raise ValueError("MQTT variable byte integer out of range")
    out = bytearray()
    while True:
        b = val % 128
        val //= 128
        if val > 0:
            b |= 0x80
        out.append(b)
        if val == 0:
            break
    return bytes(out)


def decode_varint(buf: bytes, offset: int = 0) -> Tuple[int, int]:
    mult = 1
    val = 0
    pos = offset
    nbytes = 0
    while True:
        if pos >= len(buf):
            raise ValueError("Truncated variable byte integer")
        b = buf[pos]
        pos += 1
        nbytes += 1
        if nbytes > 1 and b == 0:
            raise ValueError("Non-canonical variable byte integer encoding")
        val += (b & 0x7F) * mult
        if (b & 0x80) == 0:
            return val, pos
        mult *= 128
        if mult > 128 ** 3:
            raise ValueError("Malformed variable byte integer (>4 bytes)")


def _encode_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("!H", len(b)) + b


def _decode_str(buf: bytes, pos: int, limit: int) -> Tuple[str, int]:
    if pos + 2 > limit:
        raise ValueError("Truncated UTF-8 string length")
    ln = struct.unpack_from("!H", buf, pos)[0]
    pos += 2
    if pos + ln > limit:
        raise ValueError("Truncated UTF-8 string payload")
    return buf[pos : pos + ln].decode("utf-8"), pos + ln


@dataclass
class PublishPacket:
    topic: str
    payload: bytes
    qos: int = 0
    retain: bool = False
    dup: bool = False
    packet_id: Optional[int] = None
    user_properties: List[Tuple[str, str]] = field(default_factory=list)
    payload_format_indicator: Optional[int] = None
    message_expiry_interval: Optional[int] = None
    content_type: Optional[str] = None
    response_topic: Optional[str] = None
    correlation_data: Optional[bytes] = None


def encode_publish(pkt: PublishPacket) -> bytes:
    if pkt.qos not in (0, 1, 2):
        raise ValueError("QoS must be 0, 1, or 2 (QoS=3 is reserved/malformed)")
    if pkt.qos == 0 and pkt.dup:
        raise ValueError("MQTT 5.0 forbids DUP=1 when QoS=0")
    if not pkt.topic:
        raise ValueError("PUBLISH topic name must be non-empty")
    if "+" in pkt.topic or "#" in pkt.topic:
        raise ValueError("PUBLISH topic name must not contain wildcards (+ or #)")
    flags = (int(pkt.dup) << 3) | (pkt.qos << 1) | int(pkt.retain)
    vh = bytearray(_encode_str(pkt.topic))
    if pkt.qos > 0:
        if pkt.packet_id is None:
            raise ValueError("packet_id required for QoS > 0")
        vh += struct.pack("!H", pkt.packet_id)
    props = bytearray()
    if pkt.payload_format_indicator is not None:
        props.append(0x01)
        props.append(pkt.payload_format_indicator & 0xFF)
    if pkt.message_expiry_interval is not None:
        props.append(0x02)
        props += struct.pack("!I", pkt.message_expiry_interval)
    if pkt.content_type is not None:
        props.append(0x03)
        props += _encode_str(pkt.content_type)
    if pkt.response_topic is not None:
        props.append(0x08)
        props += _encode_str(pkt.response_topic)
    if pkt.correlation_data is not None:
        props.append(0x09)
        props += struct.pack("!H", len(pkt.correlation_data)) + pkt.correlation_data
    for k, v in pkt.user_properties:
        props.append(0x26)
        props += _encode_str(k) + _encode_str(v)
    vh += encode_varint(len(props)) + props
    body = bytes(vh) + pkt.payload
    return bytes([0x30 | flags]) + encode_varint(len(body)) + body


def decode_publish(frame: bytes) -> PublishPacket:
    if len(frame) < 2 or (frame[0] >> 4) != 3:
        raise ValueError("Not a PUBLISH packet")
    flags = frame[0] & 0x0F
    dup = bool((flags >> 3) & 1)
    qos = (flags >> 1) & 3
    retain = bool(flags & 1)
    if qos == 3:
        raise ValueError("Malformed PUBLISH: reserved QoS=3")
    if qos == 0 and dup:
        raise ValueError("Malformed PUBLISH: DUP=1 with QoS=0")
    rem_len, pos = decode_varint(frame, 1)
    end = pos + rem_len
    if end != len(frame):
        raise ValueError("Remaining length mismatch")
    topic, pos = _decode_str(frame, pos, end)
    if not topic:
        raise ValueError("Malformed PUBLISH: empty topic name")
    if "+" in topic or "#" in topic:
        raise ValueError("Malformed PUBLISH: wildcard in topic name")
    pkt_id = None
    if qos > 0:
        if pos + 2 > end:
            raise ValueError("Truncated packet identifier")
        pkt_id = struct.unpack_from("!H", frame, pos)[0]
        pos += 2
    prop_len, pos = decode_varint(frame, pos)
    prop_end = pos + prop_len
    if prop_end > end:
        raise ValueError("Property length exceeds remaining packet length")
    uprops: List[Tuple[str, str]] = []
    pfi = mei = None
    ctype = rtopic = None
    cdata = None
    while pos < prop_end:
        pid = frame[pos]
        pos += 1
        if pid == 0x01:
            if pos + 1 > prop_end:
                raise ValueError("Truncated Payload Format Indicator")
            pfi = frame[pos]; pos += 1
        elif pid == 0x02:
            if pos + 4 > prop_end:
                raise ValueError("Truncated Message Expiry Interval")
            mei = struct.unpack_from("!I", frame, pos)[0]; pos += 4
        elif pid == 0x03:
            ctype, pos = _decode_str(frame, pos, prop_end)
        elif pid == 0x08:
            rtopic, pos = _decode_str(frame, pos, prop_end)
        elif pid == 0x09:
            if pos + 2 > prop_end:
                raise ValueError("Truncated Correlation Data length")
            clen = struct.unpack_from("!H", frame, pos)[0]; pos += 2
            if pos + clen > prop_end:
                raise ValueError("Truncated Correlation Data")
            cdata = frame[pos : pos + clen]; pos += clen
        elif pid == 0x26:
            k, pos = _decode_str(frame, pos, prop_end)
            v, pos = _decode_str(frame, pos, prop_end)
            uprops.append((k, v))
        else:
            raise ValueError(f"Unsupported MQTT5 property id 0x{pid:02x}")
    if pos != prop_end:
        raise ValueError("Malformed property block boundary")
    return PublishPacket(
        topic=topic, payload=frame[pos:end], qos=qos, retain=retain, dup=dup,
        packet_id=pkt_id, user_properties=uprops,
        payload_format_indicator=pfi, message_expiry_interval=mei,
        content_type=ctype, response_topic=rtopic, correlation_data=cdata,
    )


class TopicTrie:
    """MQTT 5.0 §4.7 topic filter matcher supporting +, #, and $-prefix isolation."""

    def __init__(self):
        self.children: Dict[str, "TopicTrie"] = {}
        self.subs: Set[str] = set()

    def subscribe(self, topic_filter: str, client_id: str) -> None:
        if not topic_filter:
            raise ValueError("MQTT topic filter must be non-empty")
        parts = topic_filter.split("/")
        for idx, p in enumerate(parts):
            if "#" in p and (p != "#" or idx != len(parts) - 1):
                raise ValueError(f"Invalid # wildcard placement: {topic_filter}")
            if "+" in p and p != "+":
                raise ValueError(f"Invalid + wildcard placement: {topic_filter}")
        node = self
        for p in parts:
            node = node.children.setdefault(p, TopicTrie())
        node.subs.add(client_id)

    def match(self, topic_name: str) -> Set[str]:
        if not topic_name:
            return set()
        parts = topic_name.split("/")
        out: Set[str] = set()
        is_sys = topic_name.startswith("$")

        def dfs(node: "TopicTrie", idx: int):
            if "#" in node.children and not (idx == 0 and is_sys):
                out.update(node.children["#"].subs)
            if idx == len(parts):
                out.update(node.subs)
                return
            seg = parts[idx]
            if seg in node.children:
                dfs(node.children[seg], idx + 1)
            if "+" in node.children and not (idx == 0 and is_sys):
                dfs(node.children["+"], idx + 1)

        dfs(self, 0)
        return out
