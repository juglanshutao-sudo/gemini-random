#!/usr/bin/env python3
"""Exhaustive 9! = 362,880 permutation verifier for P03 Sujiko 3x3 puzzles."""
import itertools

PUZZLES = [
    {"name": "SJ-1", "circles": [18, 25, 17, 22], "clues": {0: 4, 2: 9, 6: 2, 8: 5}},
    {"name": "SJ-2", "circles": [20, 15, 24, 19], "clues": {0: 8, 2: 1, 6: 9, 8: 2}},
]

def solve(circles, clues):
    c0, c1, c2, c3 = circles
    sols = []
    for p in itertools.permutations(range(1, 10)):
        if any(p[k] != v for k, v in clues.items()):
            continue
        if (p[0]+p[1]+p[3]+p[4] == c0 and p[1]+p[2]+p[4]+p[5] == c1 and
            p[3]+p[4]+p[6]+p[7] == c2 and p[4]+p[5]+p[7]+p[8] == c3):
            sols.append(list(p))
    return sols

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = solve(pz["circles"], pz["clues"])
        assert len(sols) == 1, f"{pz['name']} not unique: {len(sols)}"
        print(f"{pz['name']}: SOLUTIONS={len(sols)} GRID={sols[0]}")
