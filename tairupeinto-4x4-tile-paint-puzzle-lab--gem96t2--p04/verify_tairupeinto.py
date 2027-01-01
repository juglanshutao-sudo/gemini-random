#!/usr/bin/env python3
"""Exhaustive verifier for Tairupeinto (Tilepaint) 4x4."""

PUZZLES = {
    "TP-1": {
        "regions": [
            [0, 1, 4],       # R0: L-shape top-left (3)
            [2, 3],          # R1: top-right pair (2)
            [5, 6, 9],       # R2: center (3)
            [7, 11],         # R3: right bar (2)
            [8, 12, 13],     # R4: bottom-left (3)
            [10, 14, 15],    # R5: bottom-right (3)
        ],
        "row_clues": [2, 2, 2, 2],
        "col_clues": [2, 3, 2, 1],
    },
    "TP-2": {
        "regions": [
            [0, 4, 8],       # R0 (3)
            [1, 2],          # R1 (2)
            [3, 7],          # R2 (2)
            [5, 6, 10],      # R3 (3)
            [9, 12, 13],     # R4 (3)
            [11, 14, 15],    # R5 (3)
        ],
        "row_clues": [2, 4, 3, 2],
        "col_clues": [3, 1, 3, 4],
    },
}


def solve_tilepaint(puz):
    regs = puz["regions"]
    n_reg = len(regs)
    sols = []
    for mask in range(1 << n_reg):
        grid = [0] * 16
        for ri in range(n_reg):
            if mask & (1 << ri):
                for cell in regs[ri]:
                    grid[cell] = 1
        rc = [sum(grid[r * 4:(r + 1) * 4]) for r in range(4)]
        cc = [sum(grid[r * 4 + c] for r in range(4)) for c in range(4)]
        if rc == puz["row_clues"] and cc == puz["col_clues"]:
            sols.append([ri for ri in range(n_reg) if mask & (1 << ri)])
    return sols


if __name__ == "__main__":
    for name, puz in PUZZLES.items():
        sols = solve_tilepaint(puz)
        print(f"{name}: SOLUTIONS={len(sols)} REGIONS={sols}")
        assert len(sols) == 1, f"{name} got {len(sols)} solutions"
    print("TAIRUPEINTO 4x4 VERIFIER PASS")
