"""RFC 2045 Quoted-Printable & RFC 2047 Q-Encoding Codec Engine (P14 V2)."""
from __future__ import annotations

import argparse
import sys
from typing import List

HEX = "0123456789ABCDEF"
HEX_SET = set(HEX)


def _hex_byte(b: int) -> str:
    return f"={HEX[(b >> 4) & 0xF]}{HEX[b & 0xF]}"


def qp_encode(data: bytes, max_line_len: int = 76) -> str:
    """Lossless RFC 2045 Quoted-Printable encoder (preserves CRLF; escapes bare LF as =0A)."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("data must be bytes-like")
    data = bytes(data)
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
        # Only canonical CRLF (\r\n) is emitted as a hard line break; bare LF is escaped as =0A
        if b == 0x0D and i + 1 < n and data[i + 1] == 0x0A:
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

        is_last = (i == n - 1)
        if (33 <= b <= 60) or (62 <= b <= 126):
            tok = chr(b)
        elif b in (0x20, 0x09) and not is_last:
            tok = chr(b)
        else:
            tok = _hex_byte(b)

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
    """RFC 2045 Quoted-Printable decoder with strict uppercase hex validation."""
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "=":
            if i + 2 < n and text[i + 1] == "\r" and text[i + 2] == "\n":
                i += 3
                continue
            if not strict and i + 1 < n and text[i + 1] == "\n":
                i += 2
                continue
            if i + 2 < n:
                h1, h2 = text[i + 1], text[i + 2]
                valid = (h1 in HEX_SET and h2 in HEX_SET) if strict else (h1.upper() in HEX_SET and h2.upper() in HEX_SET)
                if valid:
                    out.append(int(h1 + h2, 16))
                    i += 3
                    continue
                if strict:
                    raise ValueError(f"Invalid hex escape '={h1}{h2}' at offset {i}")
            elif strict:
                raise ValueError(f"Truncated escape at offset {i}")
            out.append(ord("="))
            i += 1
        else:
            code = ord(ch)
            if code > 127:
                if strict:
                    raise ValueError(f"Non-ASCII codepoint {code} in QP stream")
                out.extend(ch.encode("utf-8"))
            else:
                out.append(code)
            i += 1
    return bytes(out)


def q_encode_header(text: str, charset: str = "utf-8", max_word_len: int = 75) -> str:
    """RFC 2047 Q-encoding splitting into <= 75-character encoded words separated by CRLF+SP."""
    prefix = f"=?{charset}?Q?"
    suffix = "?="
    max_body = max_word_len - len(prefix) - len(suffix)
    if max_body < 6:
        raise ValueError("max_word_len too small for charset header")
    words: List[str] = []
    cur: List[str] = []
    cur_len = 0
    for ch in text:
        raw = ch.encode(charset)
        toks = []
        for b in raw:
            if b == 0x20:
                toks.append("_")
            elif (48 <= b <= 57) or (65 <= b <= 90) or (97 <= b <= 122) or b in (33, 42, 43, 45, 47):
                toks.append(chr(b))
            else:
                toks.append(_hex_byte(b))
        piece = "".join(toks)
        if cur and cur_len + len(piece) > max_body:
            words.append(f"{prefix}{''.join(cur)}{suffix}")
            cur = []
            cur_len = 0
        cur.append(piece)
        cur_len += len(piece)
    words.append(f"{prefix}{''.join(cur)}{suffix}")
    return "\r\n ".join(words)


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
