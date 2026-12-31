import struct

Z85_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#"
Z85_REV = {ch: i for i, ch in enumerate(Z85_ALPHABET)}


def encode_ascii85(data: bytes, adobe: bool = False) -> str:
    """Adobe / btoa Ascii85 encoder with 'z' zero-group compression."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    raw = bytes(data)
    out: list[str] = []
    n = len(raw)
    for i in range(0, n, 4):
        chunk = raw[i : i + 4]
        pad = 4 - len(chunk)
        if pad == 0 and chunk == b"\x00\x00\x00\x00":
            out.append("z")
            continue
        val = struct.unpack(">I", chunk + b"\x00" * pad)[0]
        chars = [0] * 5
        for j in range(4, -1, -1):
            chars[j] = (val % 85) + 33
            val //= 85
        out.append("".join(chr(c) for c in chars[: 5 - pad]))
    body = "".join(out)
    return f"<~{body}~>" if adobe else body


def decode_ascii85(text: str, adobe: bool = False) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    s = "".join(text.split())
    if adobe:
        if not (s.startswith("<~") and s.endswith("~>")):
            raise ValueError("Missing Adobe <~ ~> delimiters")
        s = s[2:-2]
    out = bytearray()
    group: list[int] = []
    for ch in s:
        if ch == "z":
            if group:
                raise ValueError("'z' shortcut cannot appear inside a 5-char group")
            out.extend(b"\x00\x00\x00\x00")
            continue
        code = ord(ch) - 33
        if not (0 <= code < 85):
            raise ValueError(f"Invalid Ascii85 character: {ch!r}")
        group.append(code)
        if len(group) == 5:
            val = 0
            for d in group:
                val = val * 85 + d
            if val > 0xFFFFFFFF:
                raise ValueError("Ascii85 32-bit overflow")
            out.extend(struct.pack(">I", val))
            group.clear()
    if group:
        if len(group) == 1:
            raise ValueError("Invalid trailing single Ascii85 character")
        pad = 5 - len(group)
        val = 0
        for d in group + [84] * pad:
            val = val * 85 + d
        if val > 0xFFFFFFFF:
            raise ValueError("Ascii85 32-bit overflow in final block")
        out.extend(struct.pack(">I", val)[: 4 - pad])
    return bytes(out)


def encode_z85(data: bytes) -> str:
    """ZeroMQ RFC 32 Z85 encoder (input length must be multiple of 4)."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    raw = bytes(data)
    if len(raw) % 4 != 0:
        raise ValueError("Z85 input length must be a multiple of 4")
    out: list[str] = []
    for i in range(0, len(raw), 4):
        val = struct.unpack(">I", raw[i : i + 4])[0]
        chars = [""] * 5
        for j in range(4, -1, -1):
            chars[j] = Z85_ALPHABET[val % 85]
            val //= 85
        out.append("".join(chars))
    return "".join(out)


def decode_z85(text: str) -> bytes:
    if not isinstance(text, str):
        raise TypeError("text must be str")
    if len(text) % 5 != 0:
        raise ValueError("Z85 encoded length must be a multiple of 5")
    out = bytearray()
    for i in range(0, len(text), 5):
        val = 0
        for ch in text[i : i + 5]:
            if ch not in Z85_REV:
                raise ValueError(f"Invalid Z85 character: {ch!r}")
            val = val * 85 + Z85_REV[ch]
        if val > 0xFFFFFFFF:
            raise ValueError("Z85 32-bit overflow")
        out.extend(struct.pack(">I", val))
    return bytes(out)
