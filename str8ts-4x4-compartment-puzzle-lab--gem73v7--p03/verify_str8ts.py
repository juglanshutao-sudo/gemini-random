#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Str8ts puzzles (exact unique solution check)."""
from itertools import product

# 4x4 Str8ts rules:
# - Digits 1..4 in white cells; no digit repeated in any row or column (including black clue digits!).
# - Every maximal contiguous run (compartment) of white cells in a row or column must form a
#   consecutive set of integers (a straight, in any order), i.e., max(run) - min(run) == len(run) - 1.
# Cells: -1 = empty black, -11..-14 = black clue digit 1..4, 0 = empty white, 1..4 = given white digit.

PUZZLES = {
    "ST-1": [
        # Row 0: [W, W, W, B]
        # Row 1: [B, W, W, W]
        # Row 2: [W, W, B, W]
        # Row 3: [W, B4, W, W]
        [2, 0, 0, -1],
        [-1, 0, 4, 0],
        [0, 0, -1, 0],
        [0, -14, 0, 1],
    ],
    "ST-2": [
        [-1, 1, 0, 2],
        [0, 2, -1, 1],
        [1, -1, 2, 0],
        [2, 0, 0, -1],
    ],
}

def is_black(v): return v < 0
def black_digit(v): return -v - 10 if v <= -11 else 0

def check_lines(grid):
    for lines in (grid, [[grid[r][c] for r in range(4)] for c in range(4)]):
        for line in lines:
            seen = set()
            run = []
            for v in line:
                if is_black(v):
                    bd = black_digit(v)
                    if bd:
                        if bd in seen: return False
                        seen.add(bd)
                    if len(run) > 1 and (max(run) - min(run) != len(run) - 1):
                        return False
                    run = []
                else:
                    if v in seen: return False
                    seen.add(v)
                    run.append(v)
            if len(run) > 1 and (max(run) - min(run) != len(run) - 1):
                return False
    return True

def solve_all(board):
    blanks = [(r, c) for r in range(4) for c in range(4) if board[r][c] == 0]
    sols = []
    # Backtracking with row/col uniqueness pruning
    grid = [row[:] for row in board]
    row_used = [set() for _ in range(4)]
    col_used = [set() for _ in range(4)]
    for r in range(4):
        for c in range(4):
            v = grid[r][c]
            d = black_digit(v) if is_black(v) else v
            if d > 0:
                row_used[r].add(d); col_used[c].add(d)

    def bt(idx):
        if idx == len(blanks):
            if check_lines(grid):
                sols.append([row[:] for row in grid])
            return
        r, c = blanks[idx]
        for d in (1, 2, 3, 4):
            if d not in row_used[r] and d not in col_used[c]:
                grid[r][c] = d; row_used[r].add(d); col_used[c].add(d)
                bt(idx + 1)
                grid[r][c] = 0; row_used[r].remove(d); col_used[c].remove(d)
    bt(0)
    return sols

if __name__ == "__main__":
    for name, b in PUZZLES.items():
        sols = solve_all(b)
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
