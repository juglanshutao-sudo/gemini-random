import struct
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

CONNECT = 1
CONNACK = 2
PUBLISH = 3
SUBSCRIBE = 8
PINGREQ = 12
PINGRESP = 13


def encode_varint(val: int) -> bytes:
    if not (0 <= val <= 268435455):
        raise ValueError("MQTT variable byte integer out of range [0, 268435455]")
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
    for i in range(4):
        if offset + i >= len(buf):
            raise ValueError("Truncated MQTT varint")
        b = buf[offset + i]
        val += (b & 0x7F) * mult
        if (b & 0x80) == 0:
            return val, offset + i + 1
        mult *= 128
    raise ValueError("Malformed MQTT varint (>4 bytes)")


def encode_utf8(s: str) -> bytes:
    raw = s.encode("utf-8")
    if len(raw) > 65535:
        raise ValueError("UTF-8 string exceeds 65535 bytes")
    return struct.pack("!H", len(raw)) + raw


def decode_utf8(buf: bytes, offset: int) -> Tuple[str, int]:
    if offset + 2 > len(buf):
        raise ValueError("Truncated UTF-8 length")
    ln = struct.unpack("!H", buf[offset:offset + 2])[0]
    end = offset + 2 + ln
    if end > len(buf):
        raise ValueError("Truncated UTF-8 payload")
    return buf[offset + 2:end].decode("utf-8"), end


@dataclass
class PublishPacket:
    topic: str
    payload: bytes
    qos: int = 0
    retain: bool = False
    dup: bool = False
    packet_id: Optional[int] = None
    user_properties: Dict[str, str] = field(default_factory=dict)


def encode_publish(pkt: PublishPacket) -> bytes:
    if pkt.qos not in (0, 1, 2):
        raise ValueError("Invalid QoS")
    if pkt.qos > 0 and pkt.packet_id is None:
        raise ValueError("QoS > 0 requires packet_id")
    flags = (int(pkt.dup) << 3) | (pkt.qos << 1) | int(pkt.retain)
    header_byte = (PUBLISH << 4) | flags
    body = bytearray()
    body.extend(encode_utf8(pkt.topic))
    if pkt.qos > 0:
        body.extend(struct.pack("!H", pkt.packet_id))
    # MQTT 5.0 Properties (User Property = 0x26)
    props = bytearray()
    for k, v in pkt.user_properties.items():
        props.append(0x26)
        props.extend(encode_utf8(k))
        props.extend(encode_utf8(v))
    body.extend(encode_varint(len(props)))
    body.extend(props)
    body.extend(pkt.payload)
    return bytes([header_byte]) + encode_varint(len(body)) + bytes(body)


def decode_publish(frame: bytes) -> PublishPacket:
    if len(frame) < 2:
        raise ValueError("Frame too short")
    ptype = frame[0] >> 4
    if ptype != PUBLISH:
        raise ValueError(f"Expected PUBLISH (3), got {ptype}")
    flags = frame[0] & 0x0F
    dup = bool((flags >> 3) & 1)
    qos = (flags >> 1) & 3
    retain = bool(flags & 1)
    rem_len, pos = decode_varint(frame, 1)
    if pos + rem_len != len(frame):
        raise ValueError("Remaining length mismatch")
    topic, pos = decode_utf8(frame, pos)
    pid = None
    if qos > 0:
        pid = struct.unpack("!H", frame[pos:pos + 2])[0]
        pos += 2
    prop_len, pos = decode_varint(frame, pos)
    prop_end = pos + prop_len
    uprops: Dict[str, str] = {}
    while pos < prop_end:
        prop_id = frame[pos]
        pos += 1
        if prop_id == 0x26:
            k, pos = decode_utf8(frame, pos)
            v, pos = decode_utf8(frame, pos)
            uprops[k] = v
        else:
            raise ValueError(f"Unsupported property id {prop_id:#x}")
    payload = frame[pos:]
    return PublishPacket(topic=topic, payload=payload, qos=qos, retain=retain, dup=dup, packet_id=pid, user_properties=uprops)


class TopicTrie:
    """MQTT 5.0 topic filter matcher supporting '+' single-level and '#' multi-level wildcards."""

    def __init__(self):
        self.root: Dict[str, object] = {}

    def subscribe(self, topic_filter: str, client_id: str) -> None:
        levels = topic_filter.split("/")
        for i, lv in enumerate(levels):
            if "#" in lv and (lv != "#" or i != len(levels) - 1):
                raise ValueError(f"Invalid '#' wildcard placement in '{topic_filter}'")
            if "+" in lv and lv != "+":
                raise ValueError(f"Invalid '+' wildcard placement in '{topic_filter}'")
        node = self.root
        for lv in levels:
            node = node.setdefault(lv, {})
        node.setdefault("$subs", set()).add(client_id)

    def match(self, topic: str) -> Set[str]:
        levels = topic.split("/")
        out: Set[str] = set()

        def dfs(node: Dict[str, object], idx: int):
            if "#" in node:
                out.update(node["#"].get("$subs", set()))
            if idx == len(levels):
                out.update(node.get("$subs", set()))
                return
            lv = levels[idx]
            if lv in node:
                dfs(node[lv], idx + 1)
            if "+" in node:
                # Per MQTT 5.0 spec, '+' at level 0 must not match $-prefixed system topics
                if not (idx == 0 and lv.startswith("$")):
                    dfs(node["+"], idx + 1)

        # Per MQTT 5.0 spec, root '#' must not match $-prefixed topics
        if levels and levels[0].startswith("$"):
            if levels[0] in self.root:
                dfs(self.root[levels[0]], 1)
        else:
            dfs(self.root, 0)
        return out
