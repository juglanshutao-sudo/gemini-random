#!/usr/bin/env python3
"""Exhaustive 4x4 Sudoku solver/verifier for Sandwich Sudoku (sum between 1 and 4)."""
from itertools import permutations

SUDOKU_4 = []
def _gen_sudoku():
    perms = list(permutations([1, 2, 3, 4]))
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)):
                continue
            if len({r0[0], r0[1], r1[0], r1[1]}) < 4 or len({r0[2], r0[3], r1[2], r1[3]}) < 4:
                continue
            for r2 in perms:
                if any(r0[c] == r2[c] or r1[c] == r2[c] for c in range(4)):
                    continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len({r2[0], r2[1], r3[0], r3[1]}) < 4 or len({r2[2], r2[3], r3[2], r3[3]}) < 4:
                    continue
                SUDOKU_4.append((r0, r1, r2, r3))
_gen_sudoku()

def crust_sum(seq):
    i1, i4 = seq.index(1), seq.index(4)
    lo, hi = (i1, i4) if i1 < i4 else (i4, i1)
    return sum(seq[lo + 1:hi])

def solve(row_clues, col_clues, givens):
    sols = []
    for g in SUDOKU_4:
        if any(g[r][c] != v for r, c, v in givens):
            continue
        if any(row_clues[r] is not None and crust_sum(g[r]) != row_clues[r] for r in range(4)):
            continue
        if any(col_clues[c] is not None and crust_sum([g[r][c] for r in range(4)]) != col_clues[c] for c in range(4)):
            continue
        sols.append(g)
    return sols

if __name__ == "__main__":
    print(f"Total 4x4 Sudoku grids: {len(SUDOKU_4)}")
    # Pick 2 distinct unique puzzles
    # Grid A: (1,2,3,4),(3,4,1,2),(2,1,4,3),(4,3,2,1)
    g1 = ((1,2,3,4),(3,4,1,2),(2,1,4,3),(4,3,2,1))
    rc1 = [crust_sum(g1[r]) for r in range(4)]
    cc1 = [crust_sum([g1[r][c] for r in range(4)]) for c in range(4)]
    s1 = solve(rc1, cc1, [(0, 0, 1), (0, 1, 2)])
    # Use a real grid from SUDOKU_4
    g2 = SUDOKU_4[137]
    rc2 = [crust_sum(g2[r]) for r in range(4)]
    cc2 = [crust_sum([g2[r][c] for r in range(4)]) for c in range(4)]
    s2 = solve(rc2, cc2, [(0, 0, g2[0][0]), (1, 2, g2[1][2])])
    print("SW-1:", rc1, cc1, "SOLUTIONS=", len(s1), "SOL=", s1[0])
    print("SW-2:", rc2, cc2, "givens=", [(0,0,g2[0][0]),(1,2,g2[1][2])], "SOLUTIONS=", len(s2), "SOL=", s2[0])
