"""Zero-dependency POSIX UUencode, XXencode, and Usenet yEnc (with CRC32) binary-to-text codec engine."""

from __future__ import annotations

import zlib

XX_ALPHABET = "+-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
XX_MAP = {ch: i for i, ch in enumerate(XX_ALPHABET)}
YENC_CRITICAL = {0x00, 0x0A, 0x0D, 0x3D}


def _uu_char(v: int) -> str:
    return "`" if v == 0 else chr(v + 32)


def _uu_val(ch: str) -> int:
    if ch == "`":
        return 0
    v = ord(ch) - 32
    if not (0 <= v <= 63):
        raise ValueError(f"Invalid UUencode character: {ch!r}")
    return v


def uu_encode(data: bytes, filename: str = "data.bin", mode: str = "644") -> str:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    lines = [f"begin {mode} {filename}"]
    for i in range(0, len(data), 45):
        chunk = data[i : i + 45]
        out = [_uu_char(len(chunk))]
        for j in range(0, len(chunk), 3):
            b0 = chunk[j]
            b1 = chunk[j + 1] if j + 1 < len(chunk) else 0
            b2 = chunk[j + 2] if j + 2 < len(chunk) else 0
            out.append(_uu_char(b0 >> 2))
            out.append(_uu_char(((b0 & 3) << 4) | (b1 >> 4)))
            out.append(_uu_char(((b1 & 15) << 2) | (b2 >> 6)))
            out.append(_uu_char(b2 & 63))
        lines.append("".join(out))
    lines.append("`")
    lines.append("end")
    return "\n".join(lines) + "\n"


def uu_decode(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    out = bytearray()
    started = False
    for raw in text.splitlines():
        if not started:
            if raw.startswith("begin "):
                started = True
            continue
        if raw.strip() == "end":
            return bytes(out)
        if not raw:
            continue
        n = _uu_val(raw[0])
        if n == 0:
            continue
        body = raw[1:]
        decoded = bytearray()
        for j in range(0, len(body), 4):
            if j + 3 >= len(body):
                break
            c0, c1, c2, c3 = (_uu_val(body[j + k]) for k in range(4))
            decoded.append(((c0 << 2) | (c1 >> 4)) & 0xFF)
            decoded.append((((c1 & 15) << 4) | (c2 >> 2)) & 0xFF)
            decoded.append((((c2 & 3) << 6) | c3) & 0xFF)
        out.extend(decoded[:n])
    raise ValueError("Missing 'end' terminator in UUencoded payload")


def xx_encode(data: bytes) -> str:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    lines = []
    for i in range(0, len(data), 45):
        chunk = data[i : i + 45]
        out = [XX_ALPHABET[len(chunk)]]
        for j in range(0, len(chunk), 3):
            b0 = chunk[j]
            b1 = chunk[j + 1] if j + 1 < len(chunk) else 0
            b2 = chunk[j + 2] if j + 2 < len(chunk) else 0
            out.append(XX_ALPHABET[b0 >> 2])
            out.append(XX_ALPHABET[((b0 & 3) << 4) | (b1 >> 4)])
            out.append(XX_ALPHABET[((b1 & 15) << 2) | (b2 >> 6)])
            out.append(XX_ALPHABET[b2 & 63])
        lines.append("".join(out))
    return "\n".join(lines)


def xx_decode(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    out = bytearray()
    for raw in text.splitlines():
        if not raw:
            continue
        if raw[0] not in XX_MAP:
            raise ValueError(f"Invalid XXencode length char: {raw[0]!r}")
        n = XX_MAP[raw[0]]
        body = raw[1:]
        decoded = bytearray()
        for j in range(0, len(body), 4):
            if j + 3 >= len(body):
                break
            vals = []
            for k in range(4):
                ch = body[j + k]
                if ch not in XX_MAP:
                    raise ValueError(f"Invalid XXencode char: {ch!r}")
                vals.append(XX_MAP[ch])
            c0, c1, c2, c3 = vals
            decoded.append(((c0 << 2) | (c1 >> 4)) & 0xFF)
            decoded.append((((c1 & 15) << 4) | (c2 >> 2)) & 0xFF)
            decoded.append((((c2 & 3) << 6) | c3) & 0xFF)
        out.extend(decoded[:n])
    return bytes(out)


def yenc_encode(data: bytes, name: str = "data.bin", line_len: int = 128) -> bytes:
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    crc = zlib.crc32(data) & 0xFFFFFFFF
    out = bytearray(f"=ybegin line={line_len} size={len(data)} name={name}\r\n".encode("ascii"))
    col = 0
    for b in data:
        v = (b + 42) & 0xFF
        if v in YENC_CRITICAL or (col == 0 and v == 0x2E):
            out.append(0x3D)
            out.append((v + 64) & 0xFF)
            col += 2
        else:
            out.append(v)
            col += 1
        if col >= line_len:
            out.extend(b"\r\n")
            col = 0
    if col > 0:
        out.extend(b"\r\n")
    out.extend(f"=yend size={len(data)} crc32={crc:08x}\r\n".encode("ascii"))
    return bytes(out)


def yenc_decode(payload: bytes) -> bytes:
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload must be bytes or bytearray")
    lines = payload.splitlines()
    if not lines or not lines[0].startswith(b"=ybegin ") or not lines[-1].startswith(b"=yend "):
        raise ValueError("Invalid yEnc framing")
    expected_crc = None
    for tok in lines[-1].decode("ascii", errors="replace").split():
        if tok.startswith("crc32="):
            expected_crc = int(tok.split("=", 1)[1], 16)
    out = bytearray()
    for line in lines[1:-1]:
        i = 0
        while i < len(line):
            b = line[i]
            if b == 0x3D:
                if i + 1 >= len(line):
                    raise ValueError("Dangling escape byte in yEnc stream")
                b = (line[i + 1] - 64) & 0xFF
                i += 2
            else:
                i += 1
            out.append((b - 42) & 0xFF)
    if expected_crc is not None and (zlib.crc32(out) & 0xFFFFFFFF) != expected_crc:
        raise ValueError("yEnc CRC32 mismatch")
    return bytes(out)
