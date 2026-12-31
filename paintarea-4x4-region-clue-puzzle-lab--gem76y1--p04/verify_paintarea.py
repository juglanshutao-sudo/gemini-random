#!/usr/bin/env python3
"""Exhaustive 2^R verifier for P04 Paintarea (Tilepaint) 4x4 puzzles."""
def solve_paintarea(regions, row_clues, col_clues):
    rids = sorted({regions[r][c] for r in range(4) for c in range(4)})
    n_reg = len(rids)
    sols = []
    for mask in range(1 << n_reg):
        shaded_regs = {rids[i] for i in range(n_reg) if (mask >> i) & 1}
        rc = [0] * 4; cc = [0] * 4
        for r in range(4):
            for c in range(4):
                if regions[r][c] in shaded_regs:
                    rc[r] += 1; cc[c] += 1
        if rc == row_clues and cc == col_clues:
            sols.append(sorted(shaded_regs))
    return sols

PUZZLES = [
    ("PA-1", [[0,0,1,2],[0,3,1,2],[3,3,4,2],[5,5,4,4]], [3, 2, 0, 0], [2, 1, 2, 0]),
    ("PA-2", [[0,1,1,2],[0,0,3,2],[4,3,3,5],[4,4,5,5]], [3, 2, 0, 0], [2, 2, 1, 0]),
]

if __name__ == "__main__":
    for name, reg, rc, cc in PUZZLES:
        sols = solve_paintarea(reg, rc, cc)
        assert len(sols) == 1, f"{name}: expected 1, got {len(sols)}"
        print(f"{name}: SOLUTIONS=1 SHADED_REGS={sols[0]}")
