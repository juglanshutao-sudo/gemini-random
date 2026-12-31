"""Exact RFC 3492 Punycode (Bootstring) Unicode-to-ASCII encoder/decoder & IDNA label helper."""
from __future__ import annotations

BASE = 36
TMIN = 1
TMAX = 26
SKEW = 38
DAMP = 700
INITIAL_BIAS = 72
INITIAL_N = 128
DELIMITER = "-"
MAX_INT = 0x7FFFFFFF


def _adapt(delta: int, numpoints: int, firsttime: bool) -> int:
    delta = delta // DAMP if firsttime else delta // 2
    delta += delta // numpoints
    k = 0
    while delta > ((BASE - TMIN) * TMAX) // 2:
        delta //= BASE - TMIN
        k += BASE
    return k + (((BASE - TMIN + 1) * delta) // (delta + SKEW))


def _encode_digit(d: int) -> str:
    if 0 <= d <= 25:
        return chr(d + ord("a"))
    if 26 <= d <= 35:
        return chr(d - 26 + ord("0"))
    raise ValueError("digit out of range")


def _decode_digit(cp: int) -> int:
    if 48 <= cp <= 57:
        return cp - 48 + 26
    if 65 <= cp <= 90:
        return cp - 65
    if 97 <= cp <= 122:
        return cp - 97
    raise ValueError(f"invalid punycode digit codepoint {cp}")


def punycode_encode(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    codepoints = [ord(c) for c in text]
    output = [c for c in text if ord(c) < 128]
    b = len(output)
    h = b
    if b > 0:
        output.append(DELIMITER)

    n = INITIAL_N
    delta = 0
    bias = INITIAL_BIAS
    while h < len(codepoints):
        m = min(cp for cp in codepoints if cp >= n)
        if m - n > (MAX_INT - delta) // (h + 1):
            raise OverflowError("punycode integer overflow")
        delta += (m - n) * (h + 1)
        n = m
        for cp in codepoints:
            if cp < n:
                delta += 1
                if delta > MAX_INT:
                    raise OverflowError("punycode delta overflow")
            elif cp == n:
                q = delta
                k = BASE
                while True:
                    t = TMIN if k <= bias else (TMAX if k >= bias + TMAX else k - bias)
                    if q < t:
                        break
                    output.append(_encode_digit(t + (q - t) % (BASE - t)))
                    q = (q - t) // (BASE - t)
                    k += BASE
                output.append(_encode_digit(q))
                bias = _adapt(delta, h + 1, h == b)
                delta = 0
                h += 1
        delta += 1
        n += 1
    return "".join(output)


def punycode_decode(encoded: str) -> str:
    if not isinstance(encoded, str):
        raise TypeError("encoded must be str")
    if any(ord(c) >= 128 for c in encoded):
        raise ValueError("punycode input must be ASCII")

    pos = encoded.rfind(DELIMITER)
    if pos == -1:
        output: List[int] = []
        idx = 0
    else:
        output = [ord(c) for c in encoded[:pos]]
        idx = pos + 1

    n = INITIAL_N
    i = 0
    bias = INITIAL_BIAS
    length = len(encoded)
    while idx < length:
        oldi = i
        w = 1
        k = BASE
        while True:
            if idx >= length:
                raise ValueError("unexpected end of punycode input")
            digit = _decode_digit(ord(encoded[idx]))
            idx += 1
            if digit > (MAX_INT - i) // w:
                raise OverflowError("punycode decode overflow")
            i += digit * w
            t = TMIN if k <= bias else (TMAX if k >= bias + TMAX else k - bias)
            if digit < t:
                break
            if w > MAX_INT // (BASE - t):
                raise OverflowError("punycode weight overflow")
            w *= BASE - t
            k += BASE
        out_len = len(output) + 1
        bias = _adapt(i - oldi, out_len, oldi == 0)
        if i // out_len > MAX_INT - n:
            raise OverflowError("punycode codepoint overflow")
        n += i // out_len
        i %= out_len
        if n > 0x10FFFF or (0xD800 <= n <= 0xDFFF):
            raise ValueError("decoded codepoint is invalid or surrogate")
        output.insert(i, n)
        i += 1
    return "".join(chr(cp) for cp in output)


def encode_idna_domain(domain: str) -> str:
    labels = domain.split(".")
    out = []
    for lbl in labels:
        if all(ord(c) < 128 for c in lbl):
            out.append(lbl.lower())
        else:
            out.append("xn--" + punycode_encode(lbl.lower()))
    for a_lbl in out:
        if len(a_lbl) > 63:
            raise ValueError("IDNA label exceeds 63-octet RFC 1035 limit")
    joined = ".".join(out)
    if len(joined) > 253:
        raise ValueError("IDNA domain exceeds 253-octet RFC 1035 limit")
    return joined
