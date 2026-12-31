#!/usr/bin/env python3
"""Exhaustive verifier for Paintarea 4x4 puzzles (each region all-black or all-white; clue = orthogonal black neighbors)."""

def solve_paintarea(regions, clues):
    n_reg = max(max(row) for row in regions) + 1
    sols = []
    for mask in range(1 << n_reg):
        board = [[(mask >> regions[r][c]) & 1 for c in range(4)] for r in range(4)]
        ok = True
        for (r, c), target in clues.items():
            cnt = sum(board[r+dr][c+dc] for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0 <= r+dr < 4 and 0 <= c+dc < 4)
            if cnt != target:
                ok = False; break
        if ok:
            sols.append([i for i in range(n_reg) if (mask >> i) & 1])
    return sols

PUZZLES = [
    ("PA-1", [[0, 0, 1, 1], [0, 2, 2, 1], [3, 2, 4, 4], [3, 3, 5, 4]], {(2, 0): 2, (2, 3): 2, (3, 2): 2, (3, 3): 1}),
    ("PA-2", [[0, 1, 1, 2], [0, 0, 3, 2], [4, 3, 3, 5], [4, 4, 5, 5]], {(1, 2): 2, (2, 1): 1, (2, 3): 2, (3, 2): 2}),
]

if __name__ == "__main__":
    for name, reg, clues in PUZZLES:
        sols = solve_paintarea(reg, clues)
        print(f"{name}: SOLUTIONS={len(sols)} BLACK_REGIONS={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected 1, got {len(sols)}"
    print("PAINTAREA VERIFIER PASS")
