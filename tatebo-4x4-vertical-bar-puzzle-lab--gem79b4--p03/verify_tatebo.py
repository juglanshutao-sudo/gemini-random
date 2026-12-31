#!/usr/bin/env python3
"""Exact solver and uniqueness verifier for 4x4 Tatebo (Vertical Bar) puzzles."""
from __future__ import annotations

N = 4

PRESETS = {
    "TB-1": {
        "name": "TB-1 · 竖柱交错 (Unique)",
        "black": {13: 2, 15: 4, 7: 4},
        "white": {12: 1, 0: 3, 8: 1, 5: 2, 14: 1},
    },
    "TB-2": {
        "name": "TB-2 · 纵横切分 (Unique)",
        "black": {11: 2, 13: 1, 0: 1},
        "white": {5: 4, 9: 2, 7: 4, 14: 1, 2: 3},
    },
}

def check_grid(grid: list[int], black_clues: dict[int, int], white_clues: dict[int, int]) -> bool:
    for idx in black_clues:
        if grid[idx] != 1:
            return False
    for idx in white_clues:
        if grid[idx] != 0:
            return False
    for r in range(N):
        for c in range(N - 1):
            if grid[r * N + c] == 1 and grid[r * N + c + 1] == 1:
                return False
    for idx, val in black_clues.items():
        r, c = divmod(idx, N)
        r0 = r
        while r0 > 0 and grid[(r0 - 1) * N + c] == 1:
            r0 -= 1
        r1 = r
        while r1 < N - 1 and grid[(r1 + 1) * N + c] == 1:
            r1 += 1
        if (r1 - r0 + 1) != val:
            return False
    for idx, val in white_clues.items():
        r, c = divmod(idx, N)
        c0 = c
        while c0 > 0 and grid[r * N + (c0 - 1)] == 0:
            c0 -= 1
        c1 = c
        while c1 < N - 1 and grid[r * N + (c1 + 1)] == 0:
            c1 += 1
        if (c1 - c0 + 1) != val:
            return False
    return True

def solve_tatebo(black_clues: dict[int, int], white_clues: dict[int, int]) -> list[list[int]]:
    sols = []
    for mask in range(1 << (N * N)):
        grid = [(mask >> i) & 1 for i in range(N * N)]
        if check_grid(grid, black_clues, white_clues):
            sols.append(grid)
    return sols

def main() -> None:
    for key, p in PRESETS.items():
        sols = solve_tatebo(p["black"], p["white"])
        assert len(sols) == 1, f"{key} expected 1 solution, got {len(sols)}"
        print(f"[PASS] {key}: SOLUTIONS={len(sols)} grid={''.join(map(str, sols[0]))}")

if __name__ == "__main__":
    main()
