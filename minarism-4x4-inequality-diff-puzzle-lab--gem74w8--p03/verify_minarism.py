#!/usr/bin/env python3
"""P03 Exhaustive Verifier: Minarism 4x4 Inequality & Difference Latin-Square Puzzle"""
import itertools

PUZZLES = [
    {
        "name": "MN-1",
        "ineqs": [(0, 2, 0, 1), (0, 2, 0, 3), (1, 1, 1, 0), (1, 1, 1, 2)],
        "diffs": [(1, 2, 1, 3, 3), (3, 2, 3, 3, 3)],
        "expected": ((1, 4, 2, 3), (3, 2, 4, 1), (4, 1, 3, 2), (2, 3, 1, 4)),
    },
    {
        "name": "MN-2",
        "ineqs": [(1, 3, 0, 3), (2, 2, 1, 2), (2, 3, 1, 3), (2, 0, 3, 0)],
        "diffs": [(2, 1, 3, 1, 3), (2, 3, 3, 3, 3)],
        "expected": ((4, 2, 1, 3), (1, 3, 4, 2), (2, 4, 3, 1), (3, 1, 2, 4)),
    },
]

def all_latin4():
    perms = list(itertools.permutations([1, 2, 3, 4]))
    out = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                out.append((r0, r1, r2, r3))
    return out

def solve(puz, latin):
    sols = []
    for g in latin:
        if any(not (g[r1][c1] < g[r2][c2]) for r1, c1, r2, c2 in puz["ineqs"]):
            continue
        if any(abs(g[r1][c1] - g[r2][c2]) != d for r1, c1, r2, c2, d in puz["diffs"]):
            continue
        sols.append(g)
    return sols

if __name__ == "__main__":
    latin = all_latin4()
    assert len(latin) == 576
    for p in PUZZLES:
        sols = solve(p, latin)
        assert len(sols) == 1 and sols[0] == p["expected"], f"{p['name']} failed: {len(sols)}"
        print(f"{p['name']}: SOLUTIONS={len(sols)} GRID={sols[0]}")
