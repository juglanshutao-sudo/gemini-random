#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for KenDoku (Calcudoku) 4x4 (576 Latin squares)."""
import itertools

PUZZLES = {
    "KD-1": [('/', 2, [0, 1]), ('-', 1, [2, 3]), ('*', 6, [4, 8]), ('+', 5, [5, 6]), ('/', 3, [7, 11]), ('-', 1, [9, 13]), ('*', 2, [10, 14]), ('+', 4, [12]), ('+', 2, [15])],
    "KD-2": [('/', 2, [0, 4]), ('-', 2, [1, 2]), ('*', 12, [3, 7]), ('+', 5, [5, 9]), ('/', 3, [6, 10]), ('-', 1, [8, 12]), ('*', 2, [11, 15]), ('+', 1, [13]), ('+', 4, [14])],
}


def all_latin_4x4():
    perms = list(itertools.permutations([1, 2, 3, 4]))
    valid = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if len(set(r3)) == 4:
                    valid.append(r0 + r1 + r2 + r3)
    return valid


def cage_ok(op, target, vals):
    if op == "+": return sum(vals) == target
    if op == "*":
        p = 1
        for v in vals: p *= v
        return p == target
    if op == "-": return abs(vals[0] - vals[1]) == target
    if op == "/":
        a, b = max(vals), min(vals)
        return a % b == 0 and a // b == target
    return False


if __name__ == "__main__":
    boards = all_latin_4x4()
    assert len(boards) == 576
    for name, cages in PUZZLES.items():
        sols = [list(g) for g in boards if all(cage_ok(op, t, [g[i] for i in cells]) for op, t, cells in cages)]
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0]}")
        assert len(sols) == 1
