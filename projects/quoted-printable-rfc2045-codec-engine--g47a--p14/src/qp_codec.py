"""RFC 2045 Quoted-Printable & RFC 2047 Q-Encoding Codec Engine (P14)."""
from __future__ import annotations

import argparse
import sys
from typing import List

HEX = "0123456789ABCDEF"


def _hex_byte(b: int) -> str:
    return f"={HEX[(b >> 4) & 0xF]}{HEX[b & 0xF]}"


def qp_encode(data: bytes, max_line_len: int = 76) -> str:
    """RFC 2045 section 6.7 Quoted-Printable encoder with soft line breaks."""
    if max_line_len < 8:
        raise ValueError("max_line_len must be >= 8")
    out_lines: List[str] = []
    cur: List[str] = []
    cur_len = 0
    n = len(data)
    i = 0

    def flush_soft() -> None:
        nonlocal cur, cur_len
        cur.append("=")
        out_lines.append("".join(cur))
        cur = []
        cur_len = 0

    while i < n:
        b = data[i]
        # Hard CRLF or LF line break
        if b == 0x0D and i + 1 < n and data[i + 1] == 0x0A:
            # Ensure trailing space/tab before hard break is encoded
            if cur and cur[-1] in (" ", "\t"):
                last_b = ord(cur.pop())
                cur_len -= 1
                tok = _hex_byte(last_b)
                if cur_len + 3 > max_line_len:
                    flush_soft()
                cur.append(tok)
                cur_len += 3
            out_lines.append("".join(cur))
            cur = []
            cur_len = 0
            i += 2
            continue
        if b == 0x0A:
            if cur and cur[-1] in (" ", "\t"):
                last_b = ord(cur.pop())
                cur_len -= 1
                tok = _hex_byte(last_b)
                if cur_len + 3 > max_line_len:
                    flush_soft()
                cur.append(tok)
                cur_len += 3
            out_lines.append("".join(cur))
            cur = []
            cur_len = 0
            i += 1
            continue

        is_last = (i == n - 1)
        if (33 <= b <= 60) or (62 <= b <= 126):
            tok = chr(b)
        elif b in (0x20, 0x09) and not is_last:
            tok = chr(b)
        else:
            tok = _hex_byte(b)

        # Reserve 1 char for potential soft '=' break if more bytes remain
        limit = max_line_len if is_last else max_line_len - 1
        if cur_len + len(tok) > limit:
            flush_soft()
        cur.append(tok)
        cur_len += len(tok)
        i += 1

    if cur or not out_lines:
        out_lines.append("".join(cur))
    return "\r\n".join(out_lines)


def qp_decode(text: str, strict: bool = True) -> bytes:
    """RFC 2045 Quoted-Printable decoder."""
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "=":
            if i + 2 <= n and text[i + 1:i + 3] == "\r\n":
                i += 3
                continue
            if i + 1 < n and text[i + 1] == "\n":
                i += 2
                continue
            if i + 2 < n:
                hx = text[i + 1:i + 3]
                try:
                    out.append(int(hx, 16))
                    i += 3
                    continue
                except ValueError:
                    if strict:
                        raise ValueError(f"Invalid hex escape '={hx}' at offset {i}")
            elif strict:
                raise ValueError(f"Truncated escape at offset {i}")
            out.append(ord("="))
            i += 1
        else:
            code = ord(ch)
            if strict and code > 127:
                raise ValueError(f"Non-ASCII byte {code} in QP stream")
            out.append(code & 0xFF)
            i += 1
    return bytes(out)


def q_encode_header(text: str, charset: str = "utf-8") -> str:
    """RFC 2047 Q-encoding for MIME headers."""
    raw = text.encode(charset)
    buf = []
    for b in raw:
        if b == 0x20:
            buf.append("_")
        elif (48 <= b <= 57) or (65 <= b <= 90) or (97 <= b <= 122) or b in (33, 42, 43, 45, 47):
            buf.append(chr(b))
        else:
            buf.append(_hex_byte(b))
    return f"=?{charset}?Q?{''.join(buf)}?="


def main() -> int:
    ap = argparse.ArgumentParser(description="RFC 2045 Quoted-Printable CLI")
    ap.add_argument("mode", choices=["encode", "decode"])
    args = ap.parse_args()
    if args.mode == "encode":
        sys.stdout.write(qp_encode(sys.stdin.buffer.read()))
    else:
        sys.stdout.buffer.write(qp_decode(sys.stdin.read()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
