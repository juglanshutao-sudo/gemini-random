import ipaddress, struct
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

TYPE_A = 1
TYPE_NS = 2
TYPE_CNAME = 5
TYPE_MX = 15
TYPE_TXT = 16
TYPE_AAAA = 28
CLASS_IN = 1


@dataclass
class DNSHeader:
    txid: int
    flags: int = 0x0100  # RD=1
    qdcount: int = 0
    ancount: int = 0
    nscount: int = 0
    arcount: int = 0


@dataclass
class DNSQuestion:
    qname: str
    qtype: int = TYPE_A
    qclass: int = CLASS_IN


@dataclass
class DNSResourceRecord:
    name: str
    rtype: int
    rclass: int
    ttl: int
    rdata_value: str  # IPv4, IPv6, domain name, TXT string, or "pref host" for MX


@dataclass
class DNSPacket:
    header: DNSHeader
    questions: List[DNSQuestion] = field(default_factory=list)
    answers: List[DNSResourceRecord] = field(default_factory=list)
    authorities: List[DNSResourceRecord] = field(default_factory=list)
    additionals: List[DNSResourceRecord] = field(default_factory=list)


def encode_domain_name(name: str, buf: bytearray, offsets: Dict[str, int], compress: bool = True) -> None:
    clean = name.strip(".")
    if not clean:
        buf.append(0)
        return
    labels = clean.split(".")
    for i in range(len(labels)):
        suffix = ".".join(labels[i:]).lower()
        if compress and suffix in offsets and offsets[suffix] < 0x3FFF:
            ptr = 0xC000 | offsets[suffix]
            buf.extend(struct.pack("!H", ptr))
            return
        if compress and suffix not in offsets and len(buf) < 0x3FFF:
            offsets[suffix] = len(buf)
        raw = labels[i].encode("ascii")
        if len(raw) > 63:
            raise ValueError(f"DNS label exceeds 63 bytes: {labels[i]}")
        buf.append(len(raw))
        buf.extend(raw)
    buf.append(0)


def decode_domain_name(data: bytes, offset: int, max_jumps: int = 16) -> Tuple[str, int]:
    labels = []
    cur = offset
    jumped = False
    end_offset = offset
    jumps = 0
    seen_ptrs = set()

    while True:
        if cur >= len(data):
            raise ValueError("Truncated DNS domain name")
        length = data[cur]
        if length == 0:
            if not jumped:
                end_offset = cur + 1
            break
        if (length & 0xC0) == 0xC0:
            if cur + 1 >= len(data):
                raise ValueError("Truncated DNS compression pointer")
            ptr = ((length & 0x3F) << 8) | data[cur + 1]
            if ptr in seen_ptrs or jumps >= max_jumps or ptr >= cur or ptr >= len(data):
                raise ValueError("DNS compression pointer loop or out-of-bounds")
            seen_ptrs.add(ptr)
            if not jumped:
                end_offset = cur + 2
                jumped = True
            cur = ptr
            jumps += 1
        elif (length & 0xC0) != 0:
            raise ValueError(f"Invalid DNS label length bits: 0x{length:02x}")
        else:
            cur += 1
            if cur + length > len(data):
                raise ValueError("Truncated DNS label payload")
            labels.append(data[cur : cur + length].decode("ascii"))
            cur += length
    return ".".join(labels), end_offset


def _encode_rdata(rr: DNSResourceRecord, buf: bytearray, offsets: Dict[str, int], compress: bool) -> bytes:
    if rr.rtype == TYPE_A:
        return ipaddress.IPv4Address(rr.rdata_value).packed
    if rr.rtype == TYPE_AAAA:
        return ipaddress.IPv6Address(rr.rdata_value).packed
    if rr.rtype in (TYPE_NS, TYPE_CNAME):
        tmp = bytearray()
        # Offset for embedded name begins right after the 10-byte RR header + 2-byte rdlength
        base_len = len(buf)
        encode_domain_name(rr.rdata_value, buf, offsets, compress=compress)
        out = bytes(buf[base_len:])
        del buf[base_len:]
        return out
    if rr.rtype == TYPE_MX:
        pref_s, host = rr.rdata_value.split(None, 1)
        pref = int(pref_s)
        base_len = len(buf)
        buf.extend(struct.pack("!H", pref))
        encode_domain_name(host, buf, offsets, compress=compress)
        out = bytes(buf[base_len:])
        del buf[base_len:]
        return out
    if rr.rtype == TYPE_TXT:
        raw = rr.rdata_value.encode("utf-8")
        if not raw:
            return b"\x00"
        out = bytearray()
        for pos in range(0, len(raw), 255):
            chunk = raw[pos : pos + 255]
            out.append(len(chunk))
            out.extend(chunk)
        return bytes(out)
    return bytes.fromhex(rr.rdata_value)


def encode_packet(pkt: DNSPacket, compress: bool = True) -> bytes:
    buf = bytearray()
    buf.extend(struct.pack("!HHHHHH", pkt.header.txid, pkt.header.flags, len(pkt.questions), len(pkt.answers), len(pkt.authorities), len(pkt.additionals)))
    offsets: Dict[str, int] = {}
    for q in pkt.questions:
        encode_domain_name(q.qname, buf, offsets, compress=compress)
        buf.extend(struct.pack("!HH", q.qtype, q.qclass))
    for section in (pkt.answers, pkt.authorities, pkt.additionals):
        for rr in section:
            encode_domain_name(rr.name, buf, offsets, compress=compress)
            buf.extend(struct.pack("!HHIH", rr.rtype, rr.rclass, rr.ttl, 0))
            rdlen_pos = len(buf) - 2
            start_rdata = len(buf)
            if rr.rtype in (TYPE_NS, TYPE_CNAME):
                encode_domain_name(rr.rdata_value, buf, offsets, compress=compress)
            elif rr.rtype == TYPE_MX:
                pref_s, host = rr.rdata_value.split(None, 1)
                buf.extend(struct.pack("!H", int(pref_s)))
                encode_domain_name(host, buf, offsets, compress=compress)
            else:
                buf.extend(_encode_rdata(rr, buf, offsets, compress))
            rdlen = len(buf) - start_rdata
            struct.pack_into("!H", buf, rdlen_pos, rdlen)
    return bytes(buf)


def decode_packet(data: bytes) -> DNSPacket:
    if len(data) < 12:
        raise ValueError("DNS packet shorter than 12-byte header")
    txid, flags, qd, an, ns, ar = struct.unpack("!HHHHHH", data[:12])
    hdr = DNSHeader(txid, flags, qd, an, ns, ar)
    off = 12
    questions = []
    for _ in range(qd):
        qname, off = decode_domain_name(data, off)
        qtype, qclass = struct.unpack("!HH", data[off : off + 4])
        off += 4
        questions.append(DNSQuestion(qname, qtype, qclass))

    def read_rrs(count: int) -> List[DNSResourceRecord]:
        nonlocal off
        out = []
        for _ in range(count):
            name, off = decode_domain_name(data, off)
            rtype, rclass, ttl, rdlen = struct.unpack("!HHIH", data[off : off + 10])
            off += 10
            rdata_start = off
            rdata_end = off + rdlen
            if rdata_end > len(data):
                raise ValueError("Truncated DNS RDATA")
            if rtype == TYPE_A:
                val = str(ipaddress.IPv4Address(data[rdata_start:rdata_end]))
            elif rtype == TYPE_AAAA:
                val = str(ipaddress.IPv6Address(data[rdata_start:rdata_end]))
            elif rtype in (TYPE_NS, TYPE_CNAME):
                val, _ = decode_domain_name(data, rdata_start)
            elif rtype == TYPE_MX:
                pref = struct.unpack("!H", data[rdata_start : rdata_start + 2])[0]
                host, _ = decode_domain_name(data, rdata_start + 2)
                val = f"{pref} {host}"
            elif rtype == TYPE_TXT:
                chunks = []
                pos = rdata_start
                while pos < rdata_end:
                    tlen = data[pos]
                    pos += 1
                    if pos + tlen > rdata_end:
                        raise ValueError("Truncated DNS TXT character-string")
                    chunks.append(data[pos : pos + tlen].decode("utf-8"))
                    pos += tlen
                val = "".join(chunks)
            else:
                val = data[rdata_start:rdata_end].hex()
            off = rdata_end
            out.append(DNSResourceRecord(name, rtype, rclass, ttl, val))
        return out

    return DNSPacket(hdr, questions, read_rrs(an), read_rrs(ns), read_rrs(ar))
