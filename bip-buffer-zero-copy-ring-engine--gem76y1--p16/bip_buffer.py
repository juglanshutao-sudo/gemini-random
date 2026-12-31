#!/usr/bin/env python3
"""
P16: Bip-Buffer (Bipartite Circular Buffer, Simon Cooke 2003) Zero-Copy Contiguous Ring Engine
Batch: 20270101-gem-76y1 (gem76y1)

Guarantees that both write reservations and read blocks are ALWAYS contiguous slices
of the backing bytearray without wrap-around splitting.
"""
import random
import time
from collections import deque


class BipBuffer:
    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._buf = bytearray(capacity)
        # Region A: primary readable region [a_start, a_end)
        self._a_start = 0
        self._a_end = 0
        # Region B: secondary wrapped region [0, b_end)
        self._b_end = 0
        self._b_in_use = False
        # Active reservation state
        self._res_start = 0
        self._res_len = 0
        self._res_in_b = False

    def __len__(self) -> int:
        return (self._a_end - self._a_start) + self._b_end

    def reserve(self, size: int):
        """Reserve up to `size` contiguous bytes; returns memoryview slice or None if no space."""
        if size <= 0 or self._res_len > 0:
            return None
        if self._b_in_use:
            avail = self._a_start - self._b_end
            if avail <= 0:
                return None
            grant = min(size, avail)
            self._res_start = self._b_end
            self._res_len = grant
            self._res_in_b = True
            return memoryview(self._buf)[self._res_start:self._res_start + grant]
        else:
            # Prefer trailing space after Region A if it fits or is >= leading space before A
            tail_avail = self.capacity - self._a_end
            head_avail = self._a_start
            if tail_avail >= size or (tail_avail >= head_avail and tail_avail > 0):
                grant = min(size, tail_avail)
                self._res_start = self._a_end
                self._res_len = grant
                self._res_in_b = False
                return memoryview(self._buf)[self._res_start:self._res_start + grant]
            elif head_avail > 0:
                grant = min(size, head_avail)
                self._res_start = 0
                self._res_len = grant
                self._res_in_b = True
                return memoryview(self._buf)[0:grant]
            return None

    def commit(self, written: int):
        if written < 0 or written > self._res_len:
            raise ValueError("Invalid commit length")
        if written > 0:
            if self._res_in_b:
                if self._a_start == self._a_end:
                    # Region A was drained while Region B reservation was active: promote B -> A
                    self._a_start = 0
                    self._a_end = self._b_end + written
                    self._b_end = 0
                    self._b_in_use = False
                else:
                    self._b_end += written
                    self._b_in_use = True
            else:
                self._a_end += written
        self._res_start = 0
        self._res_len = 0
        self._res_in_b = False

    def write(self, data: bytes) -> int:
        mv = self.reserve(len(data))
        if mv is None:
            return 0
        n = len(mv)
        mv[:n] = data[:n]
        mv.release()
        self.commit(n)
        return n

    def peek_contiguous(self) -> bytes:
        if self._a_end == self._a_start:
            return b""
        return bytes(self._buf[self._a_start:self._a_end])

    def decommit(self, size: int):
        a_len = self._a_end - self._a_start
        if size < 0 or size > a_len:
            raise ValueError("Invalid decommit size")
        self._a_start += size
        if self._a_start == self._a_end:
            if self._b_in_use:
                self._a_start = 0
                self._a_end = self._b_end
                self._b_end = 0
                self._b_in_use = False
            elif self._res_len > 0 and not self._res_in_b:
                # Preserve active Region A reservation anchor until commit()
                self._a_start = self._res_start
                self._a_end = self._res_start
            else:
                self._a_start = 0
                self._a_end = 0


def self_test() -> int:
    rng = random.Random(76016)
    bb = BipBuffer(64)
    ref = deque()
    for _ in range(3000):
        if rng.random() < 0.55:
            chunk = bytes(rng.randrange(256) for _ in range(rng.randint(1, 20)))
            n = bb.write(chunk)
            for b in chunk[:n]:
                ref.append(b)
        else:
            blk = bb.peek_contiguous()
            if blk:
                take = rng.randint(1, len(blk))
                expected = bytes(ref.popleft() for _ in range(take))
                assert blk[:take] == expected, "Byte mismatch!"
                bb.decommit(take)
        assert len(bb) == len(ref), f"Length mismatch {len(bb)} != {len(ref)}"

    # Drain remaining
    while len(bb) > 0:
        blk = bb.peek_contiguous()
        expected = bytes(ref.popleft() for _ in range(len(blk)))
        assert blk == expected
        bb.decommit(len(blk))
    assert len(ref) == 0

    # Regression Test 1: Interleaved reserve(B) -> decommit(A) -> commit(B)
    bb_i1 = BipBuffer(16)
    assert bb_i1.write(b"1234567890") == 10
    bb_i1.decommit(8)  # A=[8,10), head=8, tail=6
    mv_b = bb_i1.reserve(7)  # forces Region B at [0,7)
    assert mv_b is not None and len(mv_b) == 7
    mv_b[:] = b"ABCDEFG"
    mv_b.release()
    bb_i1.decommit(2)  # drains A while B reservation is open
    bb_i1.commit(7)    # must promote B to A without deadlock
    assert bb_i1.peek_contiguous() == b"ABCDEFG", f"Interleaved B->A failed: {bb_i1.peek_contiguous()}"
    bb_i1.decommit(7)
    assert len(bb_i1) == 0

    # Regression Test 2: Interleaved reserve(A) -> decommit(A) -> commit(A)
    bb_i2 = BipBuffer(16)
    assert bb_i2.write(b"hello") == 5
    mv_a = bb_i2.reserve(4)  # Region A reservation at [5,9)
    assert mv_a is not None and len(mv_a) == 4
    mv_a[:] = b"WXYZ"
    mv_a.release()
    bb_i2.decommit(5)  # drains A while A reservation is open
    bb_i2.commit(4)    # must publish [5,9) cleanly
    assert bb_i2.peek_contiguous() == b"WXYZ", f"Interleaved A->A failed: {bb_i2.peek_contiguous()}"
    bb_i2.decommit(4)
    assert len(bb_i2) == 0

    # Micro-benchmark: 10,000 reserve/commit/decommit cycles
    bb2 = BipBuffer(4096)
    payload = b"x" * 64
    t0 = time.perf_counter()
    for _ in range(10000):
        w = bb2.write(payload)
        assert w == 64
        blk = bb2.peek_contiguous()
        bb2.decommit(len(blk))
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"BIP-BUFFER SELF-TEST PASS: fuzz=3000 steps, 10k_cycles_ms={ms:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
