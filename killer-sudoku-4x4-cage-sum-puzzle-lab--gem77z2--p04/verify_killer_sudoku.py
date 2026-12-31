#!/usr/bin/env python3
"""P04: Killer Sudoku 4x4 Exhaustive Unique-Solution Verifier."""
from itertools import permutations

def all_sudoku_4x4():
    perms = list(permutations([1, 2, 3, 4]))
    boards = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)):
                continue
            if len({r0[0], r0[1], r1[0], r1[1]}) != 4:
                continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)):
                    continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len(set(r3)) == 4 and len({r2[0], r2[1], r3[0], r3[1]}) == 4:
                    boards.append(r0 + r1 + r2 + r3)
    return boards

PUZZLES = {
    "KS-1": [((0,), 1), ((1, 2), 5), ((3, 7), 5), ((4, 8), 5), ((5, 6), 6), ((9, 13), 4), ((10, 11, 15), 9), ((12,), 4), ((14,), 1)],
    "KS-2": [((0, 4), 3), ((1,), 4), ((2, 3, 7), 9), ((5, 9), 5), ((6,), 1), ((8, 12), 7), ((10, 11), 5), ((13, 14), 3), ((15,), 3)],
}

def solve(cages, boards):
    sols = []
    for b in boards:
        ok = True
        for cells, target in cages:
            vals = [b[i] for i in cells]
            if sum(vals) != target or len(set(vals)) != len(vals):
                ok = False
                break
        if ok:
            sols.append(b)
    return sols

if __name__ == "__main__":
    boards = all_sudoku_4x4()
    assert len(boards) == 288
    for name, cages in PUZZLES.items():
        sols = solve(cages, boards)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} SOL={list(sols[0])}")
