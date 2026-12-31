#!/usr/bin/env python3
"""
P16: 2D Fenwick Tree (Binary Indexed Tree) O(log R * log C) Submatrix Sum Engine
Batch: 20261231-gem-61g4 (gem61g4)
"""
import argparse
import random
import time


class Fenwick2D:
    """0-indexed API over 1-indexed 2D Binary Indexed Tree."""

    def __init__(self, rows: int, cols: int):
        if rows <= 0 or cols <= 0:
            raise ValueError("Dimensions must be positive")
        self.rows = rows
        self.cols = cols
        self._bit = [[0] * (cols + 1) for _ in range(rows + 1)]
        self._vals = [[0] * cols for _ in range(rows)]

    def add(self, r: int, c: int, delta: int) -> None:
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise IndexError(f"Cell ({r}, {c}) out of bounds ({self.rows}x{self.cols})")
        self._vals[r][c] += delta
        i = r + 1
        while i <= self.rows:
            row_bit = self._bit[i]
            j = c + 1
            while j <= self.cols:
                row_bit[j] += delta
                j += j & -j
            i += i & -i

    def set(self, r: int, c: int, val: int) -> None:
        self.add(r, c, val - self._vals[r][c])

    def prefix_sum(self, r: int, c: int) -> int:
        if r >= self.rows or c >= self.cols:
            raise IndexError(f"Prefix ({r}, {c}) out of bounds")
        if r < 0 or c < 0:
            return 0
        total = 0
        i = r + 1
        while i > 0:
            row_bit = self._bit[i]
            j = c + 1
            while j > 0:
                total += row_bit[j]
                j -= j & -j
            i -= i & -i
        return total

    def range_sum(self, r1: int, c1: int, r2: int, c2: int) -> int:
        if not (0 <= r1 <= r2 < self.rows and 0 <= c1 <= c2 < self.cols):
            raise IndexError(f"Invalid range ({r1},{c1})..({r2},{c2})")
        return (
            self.prefix_sum(r2, c2)
            - self.prefix_sum(r1 - 1, c2)
            - self.prefix_sum(r2, c1 - 1)
            + self.prefix_sum(r1 - 1, c1 - 1)
        )


def self_test() -> int:
    rng = random.Random(61016)
    R, C = 16, 18
    bit = Fenwick2D(R, C)
    ref = [[0] * C for _ in range(R)]
    for _ in range(3000):
        op = rng.randrange(3)
        if op == 0:
            r, c, d = rng.randrange(R), rng.randrange(C), rng.randint(-50, 50)
            bit.add(r, c, d)
            ref[r][c] += d
        elif op == 1:
            r, c, v = rng.randrange(R), rng.randrange(C), rng.randint(-100, 100)
            bit.set(r, c, v)
            ref[r][c] = v
        else:
            r1, r2 = sorted((rng.randrange(R), rng.randrange(R)))
            c1, c2 = sorted((rng.randrange(C), rng.randrange(C)))
            got = bit.range_sum(r1, c1, r2, c2)
            exp = sum(ref[r][c] for r in range(r1, r2 + 1) for c in range(c1, c2 + 1))
            assert got == exp, f"Mismatch on ({r1},{c1})..({r2},{c2}): got={got}, exp={exp}"

    # Benchmark 10k mixed ops on 64x64
    b2 = Fenwick2D(64, 64)
    t0 = time.perf_counter()
    for i in range(5000):
        b2.add(i % 64, (i * 7) % 64, i)
    for i in range(5000):
        _ = b2.range_sum(0, 0, i % 64, (i * 5) % 64)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    print(f"FENWICK2D SELF-TEST PASS: fuzz=3000 steps (0 mismatches), ops_10k_64x64_ms={elapsed_ms:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="2D Fenwick Tree Engine")
    ap.add_argument("--self-test", action="store_true", help="Run fuzz + benchmark self-test")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(self_test())
    ap.print_help()
    raise SystemExit(0)
