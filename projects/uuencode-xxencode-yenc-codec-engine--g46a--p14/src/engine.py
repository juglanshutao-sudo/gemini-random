"""Zero-Dependency POSIX UUencode, XXencode & Usenet yEnc (CRC32) Binary-to-Text Codec Engine."""

from __future__ import annotations

import re
import zlib
from typing import Tuple

XX_ALPHABET = "+-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
XX_DECODE = {ch: i for i, ch in enumerate(XX_ALPHABET)}


def _uu_char(v: int) -> str:
    return "`" if v == 0 else chr(v + 32)


def _uu_val(ch: str) -> int:
    if ch == "`":
        return 0
    v = ord(ch) - 32
    if not (0 <= v < 64):
        raise ValueError(f"Invalid UUencode character: {ch!r}")
    return v


def uu_encode(data: bytes, filename: str = "data.bin", mode: int = 0o644) -> str:
    lines = [f"begin {mode:o} {filename}"]
    for i in range(0, len(data), 45):
        chunk = data[i : i + 45]
        out = [_uu_char(len(chunk))]
        for j in range(0, len(chunk), 3):
            b0 = chunk[j]
            b1 = chunk[j + 1] if j + 1 < len(chunk) else 0
            b2 = chunk[j + 2] if j + 2 < len(chunk) else 0
            out.append(_uu_char((b0 >> 2) & 0x3F))
            out.append(_uu_char(((b0 << 4) | (b1 >> 4)) & 0x3F))
            out.append(_uu_char(((b1 << 2) | (b2 >> 6)) & 0x3F))
            out.append(_uu_char(b2 & 0x3F))
        lines.append("".join(out))
    lines.append("`")
    lines.append("end")
    return "\n".join(lines) + "\n"


def uu_decode(text: str) -> Tuple[str, bytes]:
    lines = text.splitlines()
    idx = 0
    while idx < len(lines) and not lines[idx].startswith("begin "):
        idx += 1
    if idx >= len(lines):
        raise ValueError("Missing UUencode 'begin' header")
    parts = lines[idx].split(None, 2)
    if len(parts) < 3:
        raise ValueError("Malformed UUencode 'begin' header")
    filename = parts[2]
    idx += 1
    out = bytearray()
    found_end = False
    while idx < len(lines):
        line = lines[idx]
        idx += 1
        if line == "end":
            found_end = True
            break
        if not line:
            continue
        n = _uu_val(line[0])
        if n > 45:
            raise ValueError(f"UUencode line length exceeds 45: {n}")
        if n == 0:
            continue
        body = line[1:]
        if len(body) % 4 != 0:
            raise ValueError("Malformed UUencode line: body length not a multiple of 4")
        decoded = bytearray()
        for j in range(0, len(body), 4):
            v0, v1, v2, v3 = (_uu_val(body[j + k]) for k in range(4))
            decoded.append(((v0 << 2) | (v1 >> 4)) & 0xFF)
            decoded.append(((v1 << 4) | (v2 >> 2)) & 0xFF)
            decoded.append(((v2 << 6) | v3) & 0xFF)
        if len(decoded) < n:
            raise ValueError("Truncated UUencode data line")
        out.extend(decoded[:n])
    if not found_end:
        raise ValueError("Missing UUencode 'end' trailer")
    return filename, bytes(out)


def xx_encode(data: bytes) -> str:
    lines = []
    for i in range(0, len(data), 45):
        chunk = data[i : i + 45]
        out = [XX_ALPHABET[len(chunk)]]
        for j in range(0, len(chunk), 3):
            b0 = chunk[j]
            b1 = chunk[j + 1] if j + 1 < len(chunk) else 0
            b2 = chunk[j + 2] if j + 2 < len(chunk) else 0
            out.append(XX_ALPHABET[(b0 >> 2) & 0x3F])
            out.append(XX_ALPHABET[((b0 << 4) | (b1 >> 4)) & 0x3F])
            out.append(XX_ALPHABET[((b1 << 2) | (b2 >> 6)) & 0x3F])
            out.append(XX_ALPHABET[b2 & 0x3F])
        lines.append("".join(out))
    lines.append("+")
    return "\n".join(lines) + "\n"


def xx_decode(text: str) -> bytes:
    out = bytearray()
    for line in text.splitlines():
        if not line:
            continue
        if line[0] not in XX_DECODE:
            raise ValueError(f"Invalid XXencode length char: {line[0]!r}")
        n = XX_DECODE[line[0]]
        if n > 45:
            raise ValueError(f"XXencode line length exceeds 45: {n}")
        if n == 0:
            break
        body = line[1:]
        if len(body) % 4 != 0:
            raise ValueError("Malformed XXencode line: body length not a multiple of 4")
        decoded = bytearray()
        for j in range(0, len(body), 4):
            try:
                v0, v1, v2, v3 = (XX_DECODE[body[j + k]] for k in range(4))
            except KeyError as exc:
                raise ValueError(f"Invalid XXencode char: {exc}") from exc
            decoded.append(((v0 << 2) | (v1 >> 4)) & 0xFF)
            decoded.append(((v1 << 4) | (v2 >> 2)) & 0xFF)
            decoded.append(((v2 << 6) | v3) & 0xFF)
        if len(decoded) < n:
            raise ValueError("Truncated XXencode data line")
        out.extend(decoded[:n])
    return bytes(out)


def yenc_encode(data: bytes, filename: str = "data.bin", line_len: int = 128) -> bytes:
    if isinstance(line_len, bool) or not isinstance(line_len, int) or line_len < 1:
        raise ValueError("line_len must be an integer >= 1")
    crc = zlib.crc32(data) & 0xFFFFFFFF
    header = f"=ybegin line={line_len} size={len(data)} name={filename}\r\n".encode("ascii")
    body = bytearray()
    col = 0
    for b in data:
        enc = (b + 42) & 0xFF
        if enc in (0x00, 0x0A, 0x0D, 0x3D) or (col == 0 and enc == 0x2E):
            body.append(0x3D)
            body.append((enc + 64) & 0xFF)
            col += 2
        else:
            body.append(enc)
            col += 1
        if col >= line_len:
            body.extend(b"\r\n")
            col = 0
    if col > 0:
        body.extend(b"\r\n")
    trailer = f"=yend size={len(data)} crc32={crc:08x}\r\n".encode("ascii")
    return header + bytes(body) + trailer


def yenc_decode(blob: bytes) -> Tuple[str, bytes]:
    lines = blob.splitlines()
    if not lines or not lines[0].startswith(b"=ybegin "):
        raise ValueError("Missing =ybegin header")
    hdr = lines[0].decode("ascii", errors="strict")
    name_idx = hdr.find("name=")
    filename = hdr[name_idx + 5 :].strip() if name_idx != -1 else "unknown"
    begin_size_m = re.search(r"\bsize=(\d+)\b", hdr)
    begin_size = int(begin_size_m.group(1)) if begin_size_m else None

    out = bytearray()
    expected_crc = None
    end_size = None
    found_end = False
    for line in lines[1:]:
        if line.startswith(b"=yend "):
            found_end = True
            tr = line.decode("ascii", errors="strict")
            end_size_m = re.search(r"\bsize=(\d+)\b", tr)
            if end_size_m:
                end_size = int(end_size_m.group(1))
            for tok in tr.split():
                if tok.startswith("crc32="):
                    val = tok[6:]
                    if not re.fullmatch(r"[0-9a-fA-F]{1,8}", val):
                        raise ValueError(f"Malformed yEnc crc32 field: {val!r}")
                    expected_crc = int(val, 16)
            break
        i = 0
        while i < len(line):
            b = line[i]
            if b == 0x3D:
                if i + 1 >= len(line):
                    raise ValueError("Dangling yEnc escape byte '='")
                b = (line[i + 1] - 64) & 0xFF
                i += 2
            else:
                i += 1
            out.append((b - 42) & 0xFF)
    if not found_end:
        raise ValueError("Missing =yend trailer")
    if begin_size is not None and len(out) != begin_size:
        raise ValueError(f"yEnc begin size mismatch: expected {begin_size}, got {len(out)}")
    if end_size is not None and len(out) != end_size:
        raise ValueError(f"yEnc end size mismatch: expected {end_size}, got {len(out)}")
    if expected_crc is not None:
        actual = zlib.crc32(out) & 0xFFFFFFFF
        if actual != expected_crc:
            raise ValueError(f"yEnc CRC32 mismatch: expected {expected_crc:08x}, got {actual:08x}")
    return filename, bytes(out)
