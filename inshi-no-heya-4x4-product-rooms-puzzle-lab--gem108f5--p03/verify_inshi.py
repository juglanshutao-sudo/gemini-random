#!/usr/bin/env python3
"""Exhaustive 4x4 Latin Square solver/verifier for Inshi no Heya (Factor Rooms)."""
from itertools import permutations

LATIN_4 = []


def _gen_latin():
    perms = list(permutations([1, 2, 3, 4]))
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)):
                continue
            for r2 in perms:
                if any(r0[c] == r2[c] or r1[c] == r2[c] for c in range(4)):
                    continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                LATIN_4.append((r0, r1, r2, r3))


_gen_latin()

PUZZLES = {
    "IH-1": [
        (2, [(0, 0), (0, 1)]),
        (12, [(0, 2), (1, 2)]),
        (4, [(0, 3), (1, 3)]),
        (6, [(1, 0), (2, 0)]),
        (12, [(1, 1), (2, 1)]),
        (2, [(2, 2), (2, 3)]),
        (4, [(3, 0), (3, 1)]),
        (6, [(3, 2), (3, 3)]),
    ],
    "IH-2": [
        (4, [(0, 0), (1, 0)]),
        (12, [(0, 1), (0, 2)]),
        (6, [(0, 3), (1, 3)]),
        (8, [(1, 1), (2, 1)]),
        (3, [(1, 2), (2, 2)]),
        (6, [(2, 0), (3, 0)]),
        (4, [(2, 3), (3, 3)]),
        (2, [(3, 1), (3, 2)]),
    ],
}


def solve(rooms):
    sols = []
    for g in LATIN_4:
        ok = True
        for prod, cells in rooms:
            p = 1
            for r, c in cells:
                p *= g[r][c]
            if p != prod:
                ok = False
                break
        if ok:
            sols.append(g)
    return sols


if __name__ == "__main__":
    print(f"Total 4x4 Latin Squares: {len(LATIN_4)}")
    found = {}
    for name, rooms in PUZZLES.items():
        sols = solve(rooms)
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0]}")
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
        found[name] = sols[0]
    assert found["IH-1"] != found["IH-2"], "IH-1 and IH-2 must have distinct solutions"
    print("DISTINCT_SOLUTIONS_OK")
