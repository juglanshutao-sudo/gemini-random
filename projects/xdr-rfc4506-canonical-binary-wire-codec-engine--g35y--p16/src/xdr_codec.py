"""XDR (RFC 4506) Strict 4-Byte-Aligned Binary Wire Codec (V2: canonical -0.0, finite checks, float/uhyper, expect_eof)."""
from __future__ import annotations
import argparse
import json
import math
import struct
from typing import Any, List


class XDRError(ValueError):
    pass


def _pad_len(n: int) -> int:
    return (4 - (n % 4)) % 4


class XDRPacker:
    def __init__(self) -> None:
        self._buf = bytearray()

    def get_bytes(self) -> bytes:
        return bytes(self._buf)

    def pack_int(self, v: int) -> None:
        if not isinstance(v, int) or isinstance(v, bool) or not (-2**31 <= v <= 2**31 - 1):
            raise XDRError(f"int32 out of range: {v}")
        self._buf.extend(struct.pack(">i", v))

    def pack_uint(self, v: int) -> None:
        if not isinstance(v, int) or isinstance(v, bool) or not (0 <= v <= 2**32 - 1):
            raise XDRError(f"uint32 out of range: {v}")
        self._buf.extend(struct.pack(">I", v))

    def pack_hyper(self, v: int) -> None:
        if not isinstance(v, int) or isinstance(v, bool) or not (-2**63 <= v <= 2**63 - 1):
            raise XDRError(f"int64 out of range: {v}")
        self._buf.extend(struct.pack(">q", v))

    def pack_uhyper(self, v: int) -> None:
        if not isinstance(v, int) or isinstance(v, bool) or not (0 <= v <= 2**64 - 1):
            raise XDRError(f"uint64 out of range: {v}")
        self._buf.extend(struct.pack(">Q", v))

    def pack_bool(self, v: bool) -> None:
        if not isinstance(v, bool):
            raise XDRError("Expected bool")
        self.pack_uint(1 if v else 0)

    def pack_float(self, v: float) -> None:
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(float(v)):
            raise XDRError(f"Non-finite float: {v}")
        fv = 0.0 if float(v) == 0.0 else float(v)
        self._buf.extend(struct.pack(">f", fv))

    def pack_double(self, v: float) -> None:
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(float(v)):
            raise XDRError(f"Non-finite double: {v}")
        dv = 0.0 if float(v) == 0.0 else float(v)
        self._buf.extend(struct.pack(">d", dv))

    def pack_opaque(self, data: bytes) -> None:
        if not isinstance(data, (bytes, bytearray)):
            raise XDRError("Expected bytes")
        self.pack_uint(len(data))
        self._buf.extend(data)
        self._buf.extend(b"\x00" * _pad_len(len(data)))

    def pack_string(self, s: str) -> None:
        if not isinstance(s, str):
            raise XDRError("Expected str")
        self.pack_opaque(s.encode("utf-8"))

    def pack_array(self, items: List[Any], elem_fn) -> None:
        self.pack_uint(len(items))
        for it in items:
            elem_fn(self, it)


class XDRUnpacker:
    def __init__(self, data: bytes, strict_padding: bool = True) -> None:
        self._data = bytes(data)
        self._pos = 0
        self.strict_padding = strict_padding

    @property
    def remaining(self) -> int:
        return len(self._data) - self._pos

    def expect_eof(self) -> None:
        if self.remaining != 0:
            raise XDRError(f"Unexpected {self.remaining} trailing byte(s) in XDR stream")

    def _take(self, n: int) -> bytes:
        if n < 0 or self._pos + n > len(self._data):
            raise XDRError("Truncated XDR stream")
        out = self._data[self._pos : self._pos + n]
        self._pos += n
        return out

    def unpack_int(self) -> int:
        return struct.unpack(">i", self._take(4))[0]

    def unpack_uint(self) -> int:
        return struct.unpack(">I", self._take(4))[0]

    def unpack_hyper(self) -> int:
        return struct.unpack(">q", self._take(8))[0]

    def unpack_uhyper(self) -> int:
        return struct.unpack(">Q", self._take(8))[0]

    def unpack_bool(self) -> bool:
        v = self.unpack_uint()
        if v not in (0, 1):
            raise XDRError(f"Non-canonical XDR boolean: {v}")
        return v == 1

    def unpack_float(self) -> float:
        v = struct.unpack(">f", self._take(4))[0]
        if not math.isfinite(v):
            raise XDRError("Non-finite float in XDR stream")
        return v

    def unpack_double(self) -> float:
        v = struct.unpack(">d", self._take(8))[0]
        if not math.isfinite(v):
            raise XDRError("Non-finite double in XDR stream")
        return v

    def unpack_opaque(self, max_len: int = 16 * 1024 * 1024) -> bytes:
        ln = self.unpack_uint()
        if ln > max_len:
            raise XDRError(f"Opaque length {ln} exceeds max_len {max_len}")
        body = self._take(ln)
        pad = self._take(_pad_len(ln))
        if self.strict_padding and any(b != 0 for b in pad):
            raise XDRError("Non-zero XDR padding bytes violated RFC 4506")
        return body

    def unpack_string(self) -> str:
        raw = self.unpack_opaque()
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise XDRError("Invalid UTF-8 in XDR string") from exc

    def unpack_array(self, elem_fn, max_items: int = 100000) -> List[Any]:
        cnt = self.unpack_uint()
        if cnt > max_items:
            raise XDRError(f"Array length {cnt} exceeds max_items {max_items}")
        return [elem_fn(self) for _ in range(cnt)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="XDR RFC 4506 Binary Wire Codec")
    ap.add_argument("--text", default="gemini-xdr")
    args = ap.parse_args()
    p = XDRPacker()
    p.pack_int(-42); p.pack_bool(True); p.pack_string(args.text)
    raw = p.get_bytes()
    u = XDRUnpacker(raw)
    res = {"bytes": len(raw), "int": u.unpack_int(), "bool": u.unpack_bool(), "text": u.unpack_string()}
    u.expect_eof()
    print(json.dumps(res))
