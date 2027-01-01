#!/usr/bin/env python3
"""
P16: Power-of-Two SPSC Ring Buffer Queue & Backpressure Stats Engine
Batch: 20270101-gem-94r9 (gem94r9)
"""
import argparse
import collections
import random
import sys
import time


class SPSCRingBuffer:
    """Fixed power-of-two capacity ring buffer with bitwise masking & monotonic head/tail."""
    def __init__(self, capacity: int):
        if capacity < 2 or (capacity & (capacity - 1)) != 0:
            raise ValueError(f"capacity must be a power of two >= 2, got {capacity}")
        self.capacity = capacity
        self.mask = capacity - 1
        self._buf = [None] * capacity
        self.head = 0  # next pop index (monotonic)
        self.tail = 0  # next push index (monotonic)
        self.pushed = 0
        self.popped = 0
        self.dropped = 0
        self.overwritten = 0
        self.high_water = 0

    def __len__(self) -> int:
        return self.tail - self.head

    def is_empty(self) -> bool:
        return self.head == self.tail

    def is_full(self) -> bool:
        return (self.tail - self.head) == self.capacity

    def push(self, item, overwrite: bool = False) -> bool:
        if self.is_full():
            if not overwrite:
                self.dropped += 1
                return False
            self.head += 1
            self.overwritten += 1
        self._buf[self.tail & self.mask] = item
        self.tail += 1
        self.pushed += 1
        cur = self.tail - self.head
        if cur > self.high_water:
            self.high_water = cur
        return True

    def pop(self):
        if self.is_empty():
            raise IndexError("pop from empty ring buffer")
        idx = self.head & self.mask
        val = self._buf[idx]
        self._buf[idx] = None
        self.head += 1
        self.popped += 1
        return val

    def peek(self):
        if self.is_empty():
            raise IndexError("peek from empty ring buffer")
        return self._buf[self.head & self.mask]

    def push_batch(self, items, overwrite: bool = False) -> int:
        n = 0
        for x in items:
            if self.push(x, overwrite=overwrite):
                n += 1
        return n

    def pop_batch(self, max_items: int) -> list:
        out = []
        for _ in range(min(max_items, len(self))):
            out.append(self.pop())
        return out

    def stats(self) -> dict:
        return {
            "capacity": self.capacity,
            "size": len(self),
            "pushed": self.pushed,
            "popped": self.popped,
            "dropped": self.dropped,
            "overwritten": self.overwritten,
            "high_water": self.high_water,
        }


def self_test() -> int:
    rng = random.Random(9416)
    # 1. Drop-on-full differential fuzz vs bounded list
    rb = SPSCRingBuffer(16)
    ref = collections.deque()
    for step in range(5000):
        op = rng.random()
        if op < 0.55:
            val = step
            ok = rb.push(val, overwrite=False)
            if len(ref) < 16:
                assert ok is True
                ref.append(val)
            else:
                assert ok is False
        elif op < 0.90:
            if ref:
                assert rb.peek() == ref[0]
                assert rb.pop() == ref.popleft()
            else:
                assert rb.is_empty()
        else:
            k = rng.randint(1, 5)
            got = rb.pop_batch(k)
            exp = [ref.popleft() for _ in range(min(k, len(ref)))]
            assert got == exp
        assert len(rb) == len(ref)

    # 2. Overwrite-on-full differential fuzz vs deque(maxlen=8)
    rb2 = SPSCRingBuffer(8)
    ref2 = collections.deque(maxlen=8)
    for step in range(2000):
        if rng.random() < 0.65:
            rb2.push(step, overwrite=True)
            ref2.append(step)
        elif ref2:
            assert rb2.pop() == ref2.popleft()
    assert rb2.pop_batch(8) == list(ref2)

    # 3. Throughput microbenchmark (50,000 push+pop pairs)
    rb3 = SPSCRingBuffer(1024)
    t0 = time.perf_counter()
    for i in range(50000):
        rb3.push(i)
        rb3.pop()
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"RING BUFFER SELF-TEST PASS: fuzz_drop=5000, fuzz_overwrite=2000, dropped={rb.dropped}, overwritten={rb2.overwritten}, 50k_pairs_ms={ms:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Power-of-Two SPSC Ring Buffer Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test() if args.self_test else 0)
