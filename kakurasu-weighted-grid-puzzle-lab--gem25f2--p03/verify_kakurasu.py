#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Kakurasu 5x5 puzzles."""
import sys

PUZZLES = [
    ("Puzzle 1", [11, 9, 12, 14, 12], [5, 8, 11, 13, 15], [[0,1,0,1,1],[1,0,1,0,1],[1,1,0,1,1],[0,1,1,1,1],[0,0,1,1,1]]),
    ("Puzzle 2", [4, 8, 6, 8, 7], [4, 8, 6, 8, 7], [[0,0,0,1,0],[0,0,1,0,1],[0,1,0,1,0],[1,0,1,1,0],[0,1,0,0,1]]),
]

def solve(row_sums, col_sums, limit=2):
    row_masks = {s: [] for s in range(16)}
    for m in range(32):
        row_masks[sum((c + 1) for c in range(5) if (m >> c) & 1)].append(m)
    col_rem = [0]*6
    for r in range(4, -1, -1):
        col_rem[r] = col_rem[r+1] + (r + 1)
    grid = [[0]*5 for _ in range(5)]
    cur_c = [0]*5
    sols = []
    def bt(r):
        if len(sols) >= limit: return
        if r == 5:
            if cur_c == col_sums: sols.append([row[:] for row in grid])
            return
        w = r + 1
        for m in row_masks[row_sums[r]]:
            if any(cur_c[c] + (w if (m>>c)&1 else 0) > col_sums[c] or cur_c[c] + (w if (m>>c)&1 else 0) + col_rem[r+1] < col_sums[c] for c in range(5)):
                continue
            for c in range(5):
                b = (m>>c)&1; grid[r][c] = b; cur_c[c] += w*b
            bt(r + 1)
            for c in range(5):
                cur_c[c] -= w*grid[r][c]; grid[r][c] = 0
    bt(0)
    return sols

if __name__ == "__main__":
    for name, rs, cs, exp in PUZZLES:
        sols = solve(rs, cs, limit=2)
        assert len(sols) == 1 and sols[0] == exp, f"{name} failed: {len(sols)}"
        print(f"[PASS] Kakurasu {name}: SOLUTIONS=1, matches embedded solution")
    sys.exit(0)
