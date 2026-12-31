#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P03 Gappy 4x4 puzzles (Batch 72, gem72u6)."""

PUZZLES = [
    ("GP-1", [1, 0, 1, 0], [0, 2, 0, 0]),
    ("GP-2", [0, 2, 0, 0], [1, 0, 1, 0]),
]

def solve_all(row_gaps, col_gaps):
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(sum(g[r]) != 2 for r in range(4)):
            continue
        if any(sum(g[r][c] for r in range(4)) != 2 for c in range(4)):
            continue
        rg = [max(c for c in range(4) if g[r][c]) - min(c for c in range(4) if g[r][c]) - 1 for r in range(4)]
        if rg != row_gaps:
            continue
        cg = [max(r for r in range(4) if g[r][c]) - min(r for r in range(4) if g[r][c]) - 1 for c in range(4)]
        if cg != col_gaps:
            continue
        sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for name, rg, cg in PUZZLES:
        sols = solve_all(rg, cg)
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0] if sols else []}")
        assert len(sols) == 1, f"{name} not unique!"
