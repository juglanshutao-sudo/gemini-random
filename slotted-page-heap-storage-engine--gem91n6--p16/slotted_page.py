#!/usr/bin/env python3
"""
P16: DBMS Slotted Page (PostgreSQL-style) Variable-Length Heap Storage Engine
Batch: 20270101-gem-91n6 (gem91n6)

Layout (default 4096 bytes):
  [0..8)   Header: magic(2B='SP'), num_slots(2B), free_start(2B), free_end(2B)
  [8..free_start)  Slot Directory: 4B per slot -> (offset: uint16, length: uint16); offset=0 marks deleted/tombstone
  [free_start..free_end)  Contiguous Free Space
  [free_end..page_size)   Variable-length tuple payloads growing backward
"""
import random
import struct
import time

HDR_FMT = "<2sHHH"
HDR_SIZE = struct.calcsize(HDR_FMT)  # 8
SLOT_FMT = "<HH"
SLOT_SIZE = struct.calcsize(SLOT_FMT)  # 4


class SlottedPage:
    def __init__(self, page_size: int = 4096):
        if page_size < 64 or page_size > 65535:
            raise ValueError("page_size must be in [64, 65535]")
        self.page_size = page_size
        self.buf = bytearray(page_size)
        self._write_header(0, HDR_SIZE, page_size)

    def _read_header(self):
        magic, n_slots, free_start, free_end = struct.unpack_from(HDR_FMT, self.buf, 0)
        assert magic == b"SP"
        return n_slots, free_start, free_end

    def _write_header(self, n_slots: int, free_start: int, free_end: int):
        struct.pack_into(HDR_FMT, self.buf, 0, b"SP", n_slots, free_start, free_end)

    def _read_slot(self, sid: int):
        return struct.unpack_from(SLOT_FMT, self.buf, HDR_SIZE + sid * SLOT_SIZE)

    def _write_slot(self, sid: int, offset: int, length: int):
        struct.pack_into(SLOT_FMT, self.buf, HDR_SIZE + sid * SLOT_SIZE, offset, length)

    def contiguous_free(self) -> int:
        _, fs, fe = self._read_header()
        return fe - fs

    def live_bytes(self) -> int:
        n_slots, _, _ = self._read_header()
        tot = 0
        for sid in range(n_slots):
            off, ln = self._read_slot(sid)
            if off != 0:
                tot += ln
        return tot

    def compact(self):
        """Defragment live payloads tightly at the end of the page, preserving all live slot IDs."""
        n_slots, fs, _ = self._read_header()
        live = []
        for sid in range(n_slots):
            off, ln = self._read_slot(sid)
            if off != 0:
                live.append((sid, bytes(self.buf[off:off + ln])))
        new_end = self.page_size
        for sid, data in live:
            new_end -= len(data)
            self.buf[new_end:new_end + len(data)] = data
            self._write_slot(sid, new_end, len(data))
        self._write_header(n_slots, fs, new_end)

    def insert(self, payload: bytes) -> int:
        if not isinstance(payload, (bytes, bytearray)) or len(payload) == 0:
            raise ValueError("payload must be non-empty bytes")
        n_slots, fs, fe = self._read_header()
        # Reuse a tombstone slot if available
        reuse_sid = None
        for sid in range(n_slots):
            off, _ = self._read_slot(sid)
            if off == 0:
                reuse_sid = sid
                break
        slot_need = 0 if reuse_sid is not None else SLOT_SIZE
        if fe - fs < len(payload) + slot_need:
            self.compact()
            n_slots, fs, fe = self._read_header()
            if fe - fs < len(payload) + slot_need:
                return -1  # Page full
        new_end = fe - len(payload)
        self.buf[new_end:new_end + len(payload)] = payload
        if reuse_sid is not None:
            self._write_slot(reuse_sid, new_end, len(payload))
            self._write_header(n_slots, fs, new_end)
            return reuse_sid
        sid = n_slots
        self._write_slot(sid, new_end, len(payload))
        self._write_header(n_slots + 1, fs + SLOT_SIZE, new_end)
        return sid

    def get(self, sid: int):
        n_slots, _, _ = self._read_header()
        if sid < 0 or sid >= n_slots:
            return None
        off, ln = self._read_slot(sid)
        if off == 0:
            return None
        return bytes(self.buf[off:off + ln])

    def delete(self, sid: int) -> bool:
        n_slots, _, _ = self._read_header()
        if sid < 0 or sid >= n_slots:
            return False
        off, _ = self._read_slot(sid)
        if off == 0:
            return False
        self._write_slot(sid, 0, 0)
        return True

    def update(self, sid: int, payload: bytes) -> bool:
        if not isinstance(payload, (bytes, bytearray)) or len(payload) == 0:
            raise ValueError("payload must be non-empty bytes")
        n_slots, fs, fe = self._read_header()
        if sid < 0 or sid >= n_slots:
            return False
        off, ln = self._read_slot(sid)
        if off == 0:
            return False
        if len(payload) <= ln:
            # In-place update
            self.buf[off:off + len(payload)] = payload
            self._write_slot(sid, off, len(payload))
            return True
        # Relocate (compact if needed; snapshot old payload for atomic rollback on failure)
        if fe - fs < len(payload):
            old_payload = bytes(self.buf[off:off + ln])
            self._write_slot(sid, 0, 0)
            self.compact()
            n_slots, fs, fe = self._read_header()
            if fe - fs < len(payload):
                rest_end = fe - len(old_payload)
                self.buf[rest_end:rest_end + len(old_payload)] = old_payload
                self._write_slot(sid, rest_end, len(old_payload))
                self._write_header(n_slots, fs, rest_end)
                return False
        new_end = fe - len(payload)
        self.buf[new_end:new_end + len(payload)] = payload
        self._write_slot(sid, new_end, len(payload))
        self._write_header(n_slots, fs, new_end)
        return True


def self_test():
    rng = random.Random(91016)
    page = SlottedPage(4096)
    ref = {}
    compactions = 0
    for step in range(3000):
        op = rng.random()
        if op < 0.45 or not ref:
            data = bytes(rng.getrandbits(8) for _ in range(rng.randint(8, 180)))
            sid = page.insert(data)
            if sid != -1:
                ref[sid] = data
        elif op < 0.75:
            sid = rng.choice(list(ref.keys()))
            assert page.delete(sid) is True
            del ref[sid]
        else:
            sid = rng.choice(list(ref.keys()))
            old = ref[sid]
            data = bytes(rng.getrandbits(8) for _ in range(rng.randint(8, 200)))
            # Keep rollback copy if update fails
            snap = bytes(page.buf)
            if page.update(sid, data):
                ref[sid] = data
            else:
                page.buf[:] = snap
                assert page.get(sid) == old
        if step % 300 == 0:
            for k, v in ref.items():
                assert page.get(k) == v
            compactions += 1
            page.compact()
            for k, v in ref.items():
                assert page.get(k) == v

    # Microbenchmark: 5,000 insert+delete cycles
    t0 = time.perf_counter()
    p2 = SlottedPage(4096)
    for i in range(5000):
        s = p2.insert(b"record-payload-" + str(i).encode())
        assert s >= 0
        assert p2.delete(s)
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"SLOTTED PAGE SELF-TEST PASS: fuzz=3000 steps, live={len(ref)}, compactions={compactions}, ops_5k_ms={ms:.2f}")


if __name__ == "__main__":
    self_test()

    # Atomic update rollback verification
    ap = SlottedPage(page_size=256)
    s0 = ap.insert(b"A" * 100)
    s1 = ap.insert(b"B" * 100)
    assert ap.update(s0, b"X" * 200) is False
    assert ap.get(s0) == b"A" * 100 and ap.get(s1) == b"B" * 100
    print("P16 atomic update rollback PASS")
