#!/usr/bin/env python3
"""Exhaustive Creek vertex-clue puzzle uniqueness verifier."""
from collections import deque
import sys

PUZZLES = [
    {
        "name": "Puzzle 1 (4x4 Creek)",
        "clues": {(0, 1): 2, (0, 3): 1, (0, 4): 1, (1, 1): 4, (2, 3): 1, (3, 1): 1, (3, 2): 2, (3, 3): 1, (4, 3): 1},
    },
    {
        "name": "Puzzle 2 (4x4 Creek)",
        "clues": {(0, 0): 1, (0, 1): 1, (1, 1): 3, (1, 3): 1, (2, 0): 2, (2, 2): 1, (2, 4): 0, (3, 2): 2, (3, 3): 1},
    },
]

def solve_creek(clues):
    sols = []
    for mask in range(0, (1 << 16) - 1):
        ok = True
        for (vr, vc), target in clues.items():
            cnt = 0
            for r in (vr - 1, vr):
                for c in (vc - 1, vc):
                    if 0 <= r < 4 and 0 <= c < 4 and ((mask >> (r * 4 + c)) & 1):
                        cnt += 1
            if cnt != target:
                ok = False
                break
        if not ok:
            continue
        white = [(r, c) for r in range(4) for c in range(4) if not ((mask >> (r * 4 + c)) & 1)]
        if not white:
            continue
        wset = set(white)
        q = deque([white[0]])
        vis = {white[0]}
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in wset and nb not in vis:
                    vis.add(nb)
                    q.append(nb)
        if len(vis) != len(wset):
            continue
        shaded = [(r, c) for r in range(4) for c in range(4) if ((mask >> (r * 4 + c)) & 1)]
        sols.append(shaded)
    return sols

def main():
    ok = True
    for p in PUZZLES:
        sols = solve_creek(p["clues"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        if len(sols) != 1:
            ok = False
        else:
            print("  Shaded cells:", sols[0])
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
