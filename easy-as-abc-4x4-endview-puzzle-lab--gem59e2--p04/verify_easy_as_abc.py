#!/usr/bin/env python3
"""Exhaustive 4x4 Latin-square verifier for P04 Easy as ABC (End View)."""
import itertools

PUZZLES = [('ABC-1', [('B', 3, 'A'), ('L', 2, 'B'), ('R', 1, 'B'), ('R', 3, 'C')]), ('ABC-2', [('B', 2, 'A'), ('L', 1, 'B'), ('R', 0, 'C'), ('R', 1, 'C'), ('R', 3, 'A')])]

def first_vis(seq):
    for ch in seq:
        if ch != ".": return ch
    return "."

def solve(clues):
    rows = list(itertools.permutations([".", "A", "B", "C"]))
    sols = []
    for r0 in rows:
        for r1 in rows:
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in rows:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(next(ch for ch in (".","A","B","C") if ch not in (r0[c], r1[c], r2[c])) for c in range(4))
                g = (r0, r1, r2, r3)
                mp = {
                    "T": [first_vis([g[r][c] for r in range(4)]) for c in range(4)],
                    "B": [first_vis([g[r][c] for r in range(3,-1,-1)]) for c in range(4)],
                    "L": [first_vis(g[r]) for r in range(4)],
                    "R": [first_vis(g[r][::-1]) for r in range(4)],
                }
                if all(mp[s][idx] == val for s, idx, val in clues):
                    sols.append(["".join(row) for row in g])
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve(clues)
        print(f"{name}: SOLUTIONS={len(sols)} GRID={sols[0] if sols else None}")
        assert len(sols) == 1
