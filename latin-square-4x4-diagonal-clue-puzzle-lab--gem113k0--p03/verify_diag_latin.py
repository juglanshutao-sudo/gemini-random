#!/usr/bin/env python3
"""Exact backtracking uniqueness verifier for 4x4 Diagonal Latin Square puzzles."""

PUZZLES = [
    ("DLS-1", [[0, 0, 0, 0], [3, 4, 0, 0], [0, 0, 0, 0], [2, 0, 0, 0]]),
    ("DLS-2", [[0, 0, 0, 0], [4, 0, 0, 2], [0, 0, 0, 0], [1, 0, 0, 0]]),
]

def solve_dls(clues, limit=2):
    grid = [row[:] for row in clues]
    sols = []
    def bt(idx):
        if len(sols) >= limit:
            return
        if idx == 16:
            sols.append([r[:] for r in grid])
            return
        r, c = divmod(idx, 4)
        if grid[r][c] != 0:
            v = grid[r][c]
            for j in range(4):
                if j != c and grid[r][j] == v: return
                if j != r and grid[j][c] == v: return
            if r == c:
                for k in range(4):
                    if k != r and grid[k][k] == v: return
            if r + c == 3:
                for k in range(4):
                    if k != r and grid[k][3 - k] == v: return
            bt(idx + 1)
            return
        for v in range(1, 5):
            ok = True
            for j in range(4):
                if grid[r][j] == v or grid[j][c] == v:
                    ok = False; break
            if ok and r == c:
                for k in range(4):
                    if grid[k][k] == v: ok = False; break
            if ok and r + c == 3:
                for k in range(4):
                    if grid[k][3 - k] == v: ok = False; break
            if ok:
                grid[r][c] = v
                bt(idx + 1)
                grid[r][c] = 0
    bt(0)
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_dls(clues)
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("P03 DIAGONAL LATIN SQUARE SELF-TEST PASS")
