Z85_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#"
Z85_MAP = {ch: i for i, ch in enumerate(Z85_ALPHABET)}


def encode_ascii85(data: bytes, adobe: bool = True, fold_spaces: bool = False) -> str:
    out = []
    n = len(data)
    for i in range(0, n, 4):
        chunk = data[i : i + 4]
        pad = 4 - len(chunk)
        if pad == 0 and chunk == b"\x00\x00\x00\x00":
            out.append("z")
            continue
        if fold_spaces and pad == 0 and chunk == b"    ":
            out.append("y")
            continue
        val = int.from_bytes(chunk + b"\x00" * pad, "big")
        chars = []
        for _ in range(5):
            val, rem = divmod(val, 85)
            chars.append(chr(rem + 33))
        chars.reverse()
        out.append("".join(chars[: 5 - pad]))
    body = "".join(out)
    return f"<~{body}~>" if adobe else body


def decode_ascii85(text: str, adobe: bool = True, fold_spaces: bool = True) -> bytes:
    raw = text.strip()
    if adobe:
        if not (raw.startswith("<~") and raw.endswith("~>")):
            raise ValueError("Missing Adobe ASCII85 <~ ~> delimiters")
        raw = raw[2:-2]
    s = "".join(raw.split())
    out = bytearray()
    buf = []
    for ch in s:
        if ch == "z":
            if buf:
                raise ValueError("'z' shorthand cannot appear inside a 5-char group")
            out.extend(b"\x00\x00\x00\x00")
            continue
        if fold_spaces and ch == "y":
            if buf:
                raise ValueError("'y' shorthand cannot appear inside a 5-char group")
            out.extend(b"    ")
            continue
        code = ord(ch)
        if code < 33 or code > 117:
            raise ValueError(f"Invalid ASCII85 character: {ch!r}")
        buf.append(code - 33)
        if len(buf) == 5:
            val = 0
            for d in buf:
                val = val * 85 + d
            if val > 0xFFFFFFFF:
                raise ValueError("ASCII85 5-tuple overflow")
            out.extend(val.to_bytes(4, "big"))
            buf.clear()
    if buf:
        if len(buf) == 1:
            raise ValueError("Invalid trailing single ASCII85 character")
        pad = 5 - len(buf)
        buf.extend([84] * pad)
        val = 0
        for d in buf:
            val = val * 85 + d
        if val > 0xFFFFFFFF:
            raise ValueError("ASCII85 final tuple overflow")
        out.extend(val.to_bytes(4, "big")[: 4 - pad])
    return bytes(out)


def encode_z85(data: bytes) -> str:
    if len(data) % 4 != 0:
        raise ValueError("Z85 input length must be a multiple of 4 bytes")
    out = []
    for i in range(0, len(data), 4):
        val = int.from_bytes(data[i : i + 4], "big")
        chars = []
        for _ in range(5):
            val, rem = divmod(val, 85)
            chars.append(Z85_ALPHABET[rem])
        chars.reverse()
        out.append("".join(chars))
    return "".join(out)


def decode_z85(text: str) -> bytes:
    if len(text) % 5 != 0:
        raise ValueError("Z85 encoded length must be a multiple of 5 characters")
    out = bytearray()
    for i in range(0, len(text), 5):
        val = 0
        for ch in text[i : i + 5]:
            if ch not in Z85_MAP:
                raise ValueError(f"Invalid Z85 character: {ch!r}")
            val = val * 85 + Z85_MAP[ch]
        if val > 0xFFFFFFFF:
            raise ValueError("Z85 5-tuple overflow")
        out.extend(val.to_bytes(4, "big"))
    return bytes(out)


class Ascii85StreamEncoder:
    """Incremental chunked ASCII85 encoder maintaining 4-byte residual buffer."""

    def __init__(self, adobe: bool = True, fold_spaces: bool = False):
        self.adobe = adobe
        self.fold_spaces = fold_spaces
        self._buf = bytearray()
        self._started = False

    def feed(self, chunk: bytes) -> str:
        prefix = ""
        if not self._started:
            self._started = True
            if self.adobe:
                prefix = "<~"
        self._buf.extend(chunk)
        n_full = (len(self._buf) // 4) * 4
        if n_full == 0:
            return prefix
        body = encode_ascii85(bytes(self._buf[:n_full]), adobe=False, fold_spaces=self.fold_spaces)
        del self._buf[:n_full]
        return prefix + body

    def finish(self) -> str:
        prefix = "<~" if (self.adobe and not self._started) else ""
        self._started = True
        tail = encode_ascii85(bytes(self._buf), adobe=False, fold_spaces=self.fold_spaces) if self._buf else ""
        self._buf.clear()
        return prefix + tail + ("~>" if self.adobe else "")


class Ascii85StreamDecoder:
    """Incremental chunked ASCII85 decoder."""

    def __init__(self, adobe: bool = True, fold_spaces: bool = True):
        self.adobe = adobe
        self.fold_spaces = fold_spaces
        self._chunks: list[str] = []

    def feed(self, text_chunk: str) -> bytes:
        self._chunks.append(text_chunk)
        return b""

    def finish(self) -> bytes:
        full = "".join(self._chunks)
        self._chunks.clear()
        return decode_ascii85(full, adobe=self.adobe, fold_spaces=self.fold_spaces)
