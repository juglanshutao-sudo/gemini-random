#!/usr/bin/env python3
"""Exhaustive 4x4 Killer Sudoku verifier over all 288 valid 4x4 Sudoku grids."""
import itertools

def all_4x4_sudokus():
    perms = list(itertools.permutations([1, 2, 3, 4]))
    grids = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)): continue
            if len({r0[0], r0[1], r1[0], r1[1]}) != 4: continue
            if len({r0[2], r0[3], r1[2], r1[3]}) != 4: continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len(set(r3)) != 4: continue
                if len({r2[0], r2[1], r3[0], r3[1]}) != 4: continue
                if len({r2[2], r2[3], r3[2], r3[3]}) != 4: continue
                grids.append(r0 + r1 + r2 + r3)
    return grids

PUZZLES = {
    "KS-1": [
        ([0, 1, 2], 6), ([3, 7, 11], 9), ([4], 3), ([5, 9], 5),
        ([6, 10], 5), ([8, 12], 6), ([13, 14], 5), ([15], 1),
    ],
    "KS-2": [
        ([0, 1], 6), ([2, 6, 10], 6), ([3], 3), ([4, 8, 12], 8),
        ([5, 9], 5), ([7, 11], 5), ([13, 14], 5), ([15], 2),
    ],
}

def solve(cages, all_grids):
    sols = []
    for g in all_grids:
        ok = True
        for cells, target in cages:
            vals = [g[i] for i in cells]
            if sum(vals) != target or len(set(vals)) != len(vals):
                ok = False; break
        if ok:
            sols.append(g)
    return sols

if __name__ == "__main__":
    grids = all_4x4_sudokus()
    assert len(grids) == 288
    for name, cages in PUZZLES.items():
        sols = solve(cages, grids)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} GRID={list(sols[0])}")
