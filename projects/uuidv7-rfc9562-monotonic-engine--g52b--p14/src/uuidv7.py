"""RFC 9562 UUIDv7 Monotonic Generator, Parser & Timestamp Extractor."""
import os
import re
import time

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z", re.I)


class UUIDv7Generator:
    def __init__(self):
        self._last_ms = -1
        self._seq = 0

    def generate(self, timestamp_ms: int | None = None) -> str:
        ms = int(time.time() * 1000) if timestamp_ms is None else timestamp_ms
        if isinstance(ms, bool) or not isinstance(ms, int) or not (0 <= ms < (1 << 48)):
            raise ValueError("timestamp_ms must be 48-bit non-negative integer")
        if ms <= self._last_ms:
            next_ms = self._last_ms
            next_seq = self._seq + 1
            if next_seq >= (1 << 12):
                next_ms += 1
                next_seq = 0
                if next_ms >= (1 << 48):
                    raise OverflowError("48-bit UUIDv7 timestamp exhausted on sequence rollover")
            self._last_ms = next_ms
            self._seq = next_seq
            ms = next_ms
        else:
            self._last_ms = ms
            self._seq = int.from_bytes(os.urandom(2), "big") & 0x0FFF
        rand_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
        val = (ms << 80) | (0x7 << 76) | (self._seq << 64) | (0x2 << 62) | rand_b
        h = f"{val:032x}"
        return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def parse_uuidv7_ms(u: str) -> int:
    if not isinstance(u, str) or not UUID_RE.fullmatch(u):
        raise ValueError("Invalid RFC 9562 UUIDv7")
    return int(u.replace("-", "")[:12], 16)
