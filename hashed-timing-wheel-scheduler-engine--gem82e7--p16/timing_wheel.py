#!/usr/bin/env python3
"""
P16: Hashed Timing Wheel O(1) Timer Scheduler Engine (Varghese & Lauck, 1987)
Batch: 20270101-gem-82e7 (gem82e7)
"""
import argparse
import heapq
import random
import sys
import time


class HashedTimingWheel:
    """Single-level hashed timing wheel with O(1) schedule, O(1) cancel, and amortized O(1) tick."""

    def __init__(self, wheel_size: int = 64):
        if wheel_size <= 0 or (wheel_size & (wheel_size - 1)) != 0:
            raise ValueError("wheel_size must be a positive power of 2")
        self.wheel_size = wheel_size
        self.mask = wheel_size - 1
        self.buckets = [dict() for _ in range(wheel_size)]
        self.index = {}  # task_id -> bucket_idx
        self.current_tick = 0

    def schedule(self, task_id: int, delay: int) -> None:
        if delay < 0:
            raise ValueError("delay must be non-negative")
        if task_id in self.index:
            self.cancel(task_id)
        if delay == 0:
            delay = 1
        target_tick = self.current_tick + delay
        slot = target_tick & self.mask
        rounds = (delay - 1) // self.wheel_size
        self.buckets[slot][task_id] = rounds
        self.index[task_id] = slot

    def cancel(self, task_id: int) -> bool:
        slot = self.index.pop(task_id, None)
        if slot is None:
            return False
        self.buckets[slot].pop(task_id, None)
        return True

    def tick(self, steps: int = 1) -> list:
        fired = []
        for _ in range(steps):
            self.current_tick += 1
            slot = self.current_tick & self.mask
            bucket = self.buckets[slot]
            due = []
            for tid, rounds in bucket.items():
                if rounds <= 0:
                    due.append(tid)
                else:
                    bucket[tid] = rounds - 1
            for tid in due:
                del bucket[tid]
                del self.index[tid]
                fired.append((self.current_tick, tid))
        return fired

    def __len__(self) -> int:
        return len(self.index)


def self_test() -> int:
    rng = random.Random(202782)
    tw = HashedTimingWheel(wheel_size=64)
    # Reference heapq scheduler: (fire_tick, task_id) + active set
    ref_heap = []
    ref_active = {}
    next_id = 1
    now = 0

    for _ in range(3000):
        op = rng.random()
        if op < 0.55:
            tid = next_id; next_id += 1
            delay = rng.randint(1, 220)
            tw.schedule(tid, delay)
            fire = now + delay
            ref_active[tid] = fire
            heapq.heappush(ref_heap, (fire, tid))
        elif op < 0.72 and ref_active:
            tid = rng.choice(list(ref_active.keys()))
            assert tw.cancel(tid) is True
            del ref_active[tid]
        else:
            steps = rng.randint(1, 5)
            got = tw.tick(steps)
            now += steps
            exp = []
            while ref_heap and ref_heap[0][0] <= now:
                fire, tid = heapq.heappop(ref_heap)
                if ref_active.get(tid) == fire:
                    del ref_active[tid]
                    exp.append((fire, tid))
            assert sorted(got) == sorted(exp), f"Mismatch at tick {now}: {got} vs {exp}"
            assert len(tw) == len(ref_active)

    # Throughput micro-benchmark: 10,000 timers across 512 ticks
    t0 = time.perf_counter()
    tw2 = HashedTimingWheel(wheel_size=128)
    for i in range(10000):
        tw2.schedule(i, (i % 500) + 1)
    fired = tw2.tick(512)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert len(fired) == 10000 and len(tw2) == 0
    print(f"TIMING-WHEEL SELF-TEST PASS: fuzz=3000 steps, bench_10k_ms={dt_ms:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Hashed Timing Wheel O(1) Timer Scheduler")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test() if args.self_test else self_test())
