#!/usr/bin/env python3
"""Exhaustive verifier for StarDance 4x4 Star-Region-Arrow Logic Puzzles."""
from itertools import permutations

N = 4

def solve_stardance(regions, arrows):
    sols = []
    for perm in permutations(range(N)):
        stars = {(r, perm[r]) for r in range(N)}
        if any(abs(r1 - r2) <= 1 and abs(c1 - c2) <= 1 for (r1, c1) in stars for (r2, c2) in stars if (r1, c1) != (r2, c2)):
            continue
        if len({regions[r][c] for (r, c) in stars}) != N:
            continue
        ok = True
        for (r, c), d in arrows.items():
            if (r, c) in stars:
                ok = False; break
            dr, dc = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}[d]
            nr, nc = r + dr, c + dc
            hit = False
            while 0 <= nr < N and 0 <= nc < N:
                if (nr, nc) in stars:
                    hit = True; break
                nr += dr; nc += dc
            if not hit:
                ok = False; break
        if ok:
            sols.append(sorted(r * N + c for (r, c) in stars))
    return sols

PUZZLES = {
    "SD-1": (
        [[0,0,1,1],[0,2,1,1],[2,2,2,3],[0,3,3,3]],
        {(0, 0): "R", (3, 3): "L"}
    ),
    "SD-2": (
        [[0,1,1,1],[0,0,2,1],[3,0,2,2],[3,3,3,2]],
        {(0, 3): "L", (3, 0): "R"}
    ),
}

if __name__ == "__main__":
    for name, (reg, arr) in PUZZLES.items():
        sols = solve_stardance(reg, arr)
        assert len(sols) == 1, f"{name}: expected unique solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} STARS={sols[0]}")
    print("P04 STARDANCE VERIFY PASS")
