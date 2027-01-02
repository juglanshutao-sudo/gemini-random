#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for 4x4 0h h1 (Oh-Hi) binary balance puzzles."""

# Rules on 4x4 binary grid (0=Red, 1=Blue):
# 1. Every row and every column has exactly two 0s and two 1s.
# 2. No three consecutive identical colors horizontally or vertically.
# 3. All 4 rows are pairwise distinct, and all 4 columns are pairwise distinct.
PUZZLES = [
    {"id": "OH-1", "fixed": {3: 1, 4: 0, 6: 0, 14: 0}},
    {"id": "OH-2", "fixed": {5: 1, 8: 1, 9: 1, 14: 0}},
]


def is_valid(mask: int) -> bool:
    rows = []
    for r in range(4):
        row = [(mask >> (r * 4 + c)) & 1 for c in range(4)]
        if sum(row) != 2:
            return False
        if (row[0] == row[1] == row[2]) or (row[1] == row[2] == row[3]):
            return False
        rows.append(tuple(row))
    if len(set(rows)) != 4:
        return False
    cols = []
    for c in range(4):
        col = tuple(rows[r][c] for r in range(4))
        if sum(col) != 2:
            return False
        if (col[0] == col[1] == col[2]) or (col[1] == col[2] == col[3]):
            return False
        cols.append(col)
    return len(set(cols)) == 4


def solve(fixed: dict):
    sols = []
    for mask in range(1 << 16):
        ok = True
        for idx, val in fixed.items():
            if ((mask >> idx) & 1) != val:
                ok = False; break
        if ok and is_valid(mask):
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols


if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["fixed"])
        print(f"{p['id']}: SOLUTIONS={len(sols)} BLUES={sols[0] if sols else None}")
        assert len(sols) == 1, f"{p['id']} not unique: {len(sols)}"
    print("OH-HI VERIFIER PASS")
