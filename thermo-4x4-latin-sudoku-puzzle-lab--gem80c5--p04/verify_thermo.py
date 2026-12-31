#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for 4x4 Thermo-Sudoku (2x2 boxes + strictly increasing thermometers)."""
import itertools

# Generate all 288 valid 4x4 Sudoku grids
def all_4x4_sudokus():
    perms = list(itertools.permutations([1, 2, 3, 4]))
    grids = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)):
                continue
            if len({r0[0], r0[1], r1[0], r1[1]}) != 4 or len({r0[2], r0[3], r1[2], r1[3]}) != 4:
                continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)):
                    continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len(set(r3)) == 4 and len({r2[0], r2[1], r3[0], r3[1]}) == 4 and len({r2[2], r2[3], r3[2], r3[3]}) == 4:
                    grids.append([r0, r1, r2, r3])
    return grids

GRIDS = all_4x4_sudokus()

PUZZLES = [
    {
        "id": "TH-1",
        "thermos": [[(0, 0), (0, 1), (1, 1)], [(2, 3), (2, 2), (3, 2)], [(3, 0), (2, 0), (1, 0)]],
        "givens": {(0, 3): 3},
    },
    {
        "id": "TH-2",
        "thermos": [[(0, 3), (1, 3), (1, 2)], [(3, 0), (2, 0), (2, 1)], [(0, 1), (0, 0), (1, 0)]],
        "givens": {(2, 1): 3},
    },
]

def solve_thermo(thermos, givens):
    sols = []
    for g in GRIDS:
        if any(g[r][c] != v for (r, c), v in givens.items()):
            continue
        ok = True
        for th in thermos:
            vals = [g[r][c] for r, c in th]
            if any(vals[i] >= vals[i + 1] for i in range(len(vals) - 1)):
                ok = False
                break
        if ok:
            sols.append(g)
    return sols

if __name__ == "__main__":
    print(f"Total 4x4 Sudoku grids: {len(GRIDS)}")
    for p in PUZZLES:
        sols = solve_thermo(p["thermos"], p["givens"])
        print(f"{p['id']}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
