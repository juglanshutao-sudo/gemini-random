"""Intel HEX (I8HEX/I32HEX) and Motorola S-Record (S0-S9) binary firmware codec V2."""

from __future__ import annotations


def encode_ihex(segments: dict[int, bytes], bytes_per_line: int = 16) -> str:
    if not (1 <= bytes_per_line <= 255):
        raise ValueError("bytes_per_line must be in 1..255.")
    lines = []
    current_upper = -1
    for base_addr in sorted(segments.keys()):
        data = segments[base_addr]
        if base_addr < 0 or base_addr + len(data) > 0x100000000:
            raise ValueError("Address out of 32-bit range.")
        offset = 0
        while offset < len(data):
            addr = base_addr + offset
            upper = (addr >> 16) & 0xFFFF
            if upper != current_upper and (upper != 0 or current_upper != -1):
                rec = bytes([2, 0, 0, 4, (upper >> 8) & 0xFF, upper & 0xFF])
                chk = (-sum(rec)) & 0xFF
                lines.append(":" + rec.hex().upper() + f"{chk:02X}")
                current_upper = upper
            low = addr & 0xFFFF
            chunk_len = min(bytes_per_line, len(data) - offset, 0x10000 - low)
            chunk = data[offset : offset + chunk_len]
            rec = bytes([chunk_len, (low >> 8) & 0xFF, low & 0xFF, 0]) + chunk
            chk = (-sum(rec)) & 0xFF
            lines.append(":" + rec.hex().upper() + f"{chk:02X}")
            offset += chunk_len
    lines.append(":00000001FF")
    return "\n".join(lines) + "\n"


def decode_ihex(text: str) -> dict[int, int]:
    """Decode Intel HEX into {address: byte_value} with ESA 20-bit wrap, strict EOF & no trailing garbage."""
    mem: dict[int, int] = {}
    upper = 0
    mode = "ela"
    saw_eof = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if saw_eof:
            raise ValueError(f"Line {lineno}: unexpected content after Intel HEX EOF.")
        if not s.startswith(":"):
            raise ValueError(f"Line {lineno}: missing ':' start code.")
        hex_body = s[1:]
        if len(hex_body) < 10 or len(hex_body) % 2 != 0:
            raise ValueError(f"Line {lineno}: malformed Intel HEX length.")
        try:
            b = bytes.fromhex(hex_body)
        except ValueError as exc:
            raise ValueError(f"Line {lineno}: invalid hex characters.") from exc
        if (sum(b) & 0xFF) != 0:
            raise ValueError(f"Line {lineno}: checksum mismatch.")
        count = b[0]
        addr = (b[1] << 8) | b[2]
        rtype = b[3]
        payload = b[4:-1]
        if len(payload) != count:
            raise ValueError(f"Line {lineno}: byte count mismatch.")
        if rtype == 0x00:
            for i, byte_val in enumerate(payload):
                off16 = (addr + i) & 0xFFFF
                full = ((upper + off16) & 0xFFFFF) if mode == "esa" else (upper + off16)
                mem[full] = byte_val
        elif rtype == 0x01:
            if count != 0 or addr != 0:
                raise ValueError(f"Line {lineno}: invalid non-empty EOF record.")
            saw_eof = True
        elif rtype == 0x02:
            if count != 2:
                raise ValueError(f"Line {lineno}: invalid ESA record.")
            upper = ((payload[0] << 8) | payload[1]) << 4
            mode = "esa"
        elif rtype == 0x04:
            if count != 2:
                raise ValueError(f"Line {lineno}: invalid ELA record.")
            upper = ((payload[0] << 8) | payload[1]) << 16
            mode = "ela"
        elif rtype in (0x03, 0x05):
            pass
        else:
            raise ValueError(f"Line {lineno}: unsupported record type 0x{rtype:02X}.")
    if not saw_eof:
        raise ValueError("Missing Intel HEX EOF record (:00000001FF).")
    return mem


def encode_srec(segments: dict[int, bytes], bytes_per_line: int = 16, header: bytes = b"HDR") -> str:
    if not (1 <= bytes_per_line <= 250):
        raise ValueError("bytes_per_line must be in 1..250.")
    lines = []

    def _mk(rtype: str, addr_bytes: bytes, data: bytes) -> str:
        body = bytes([len(addr_bytes) + len(data) + 1]) + addr_bytes + data
        chk = (~sum(body)) & 0xFF
        return rtype + body.hex().upper() + f"{chk:02X}"

    lines.append(_mk("S0", b"\x00\x00", header))
    max_addr = max((a + len(d) for a, d in segments.items()), default=0)
    use_32 = max_addr > 0xFFFF
    for base_addr in sorted(segments.keys()):
        data = segments[base_addr]
        for off in range(0, len(data), bytes_per_line):
            addr = base_addr + off
            chunk = data[off : off + bytes_per_line]
            if use_32:
                lines.append(_mk("S3", addr.to_bytes(4, "big"), chunk))
            else:
                lines.append(_mk("S1", addr.to_bytes(2, "big"), chunk))
    lines.append(_mk("S7", b"\x00\x00\x00\x00", b"") if use_32 else _mk("S9", b"\x00\x00", b""))
    return "\n".join(lines) + "\n"


def decode_srec(text: str) -> dict[int, int]:
    """Decode Motorola S-Record (S0-S9) requiring valid address lengths, checksums, and S7/S8/S9 terminator."""
    mem: dict[int, int] = {}
    addr_lens = {"S0": 2, "S1": 2, "S2": 3, "S3": 4, "S5": 2, "S6": 3, "S7": 4, "S8": 3, "S9": 2}
    saw_term = False
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if saw_term:
            raise ValueError(f"Line {lineno}: unexpected content after S-Record terminator.")
        rtype = s[:2].upper()
        if rtype not in addr_lens:
            raise ValueError(f"Line {lineno}: unknown S-Record type '{rtype}'.")
        try:
            b = bytes.fromhex(s[2:])
        except ValueError as exc:
            raise ValueError(f"Line {lineno}: invalid hex.") from exc
        alen = addr_lens[rtype]
        if len(b) < alen + 2 or b[0] != len(b) - 1:
            raise ValueError(f"Line {lineno}: S-Record length/address truncated.")
        if (sum(b) & 0xFF) != 0xFF:
            raise ValueError(f"Line {lineno}: S-Record checksum mismatch.")
        addr = int.from_bytes(b[1 : 1 + alen], "big")
        payload = b[1 + alen : -1]
        if rtype in ("S1", "S2", "S3"):
            for i, byte_val in enumerate(payload):
                mem[addr + i] = byte_val
        elif rtype in ("S7", "S8", "S9"):
            saw_term = True
    if not saw_term:
        raise ValueError("Missing S-Record terminator (S7/S8/S9).")
    return mem
