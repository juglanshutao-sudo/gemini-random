#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Killer Sudoku 4x4 (288 valid 4x4 Sudokus)."""
import itertools

PUZZLES = {
    "KS-1": [(3, [0, 1]), (7, [2, 3]), (5, [4, 8]), (5, [5, 6]), (5, [7, 11]), (4, [9, 13]), (6, [10, 14]), (4, [12]), (1, [15])],
    "KS-2": [(3, [0, 4]), (6, [1, 2]), (7, [3, 7]), (4, [5, 9]), (4, [6, 10]), (7, [8, 12]), (3, [11, 15]), (2, [13]), (4, [14])],
}


def all_4x4_sudokus():
    perms = list(itertools.permutations([1, 2, 3, 4]))
    valid = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)): continue
            if len({r0[0], r0[1], r1[0], r1[1]}) < 4 or len({r0[2], r0[3], r1[2], r1[3]}) < 4: continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len(set(r3)) == 4 and len({r2[0], r2[1], r3[0], r3[1]}) == 4 and len({r2[2], r2[3], r3[2], r3[3]}) == 4:
                    valid.append(r0 + r1 + r2 + r3)
    return valid


if __name__ == "__main__":
    boards = all_4x4_sudokus()
    assert len(boards) == 288
    for name, cages in PUZZLES.items():
        sols = [list(g) for g in boards if all(sum(g[i] for i in cells) == s and len({g[i] for i in cells}) == len(cells) for s, cells in cages)]
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0]}")
        assert len(sols) == 1
