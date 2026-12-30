#!/usr/bin/env python3
"""Exhaustive Corral / Bag visibility-loop puzzle uniqueness verifier."""
from collections import deque
import sys

PUZZLES = [
    {
        "name": "Puzzle 1 (4x4 Corral)",
        "rows": 4,
        "cols": 4,
        "clues": {(0, 2): 3, (1, 1): 5, (1, 3): 5, (2, 0): 5, (2, 3): 5},
    },
    {
        "name": "Puzzle 2 (4x4 Corral)",
        "rows": 4,
        "cols": 4,
        "clues": {(0, 2): 4, (2, 1): 4, (2, 2): 6, (2, 3): 3, (3, 1): 3},
    },
]

def solve_corral(R, C, clues):
    N = R * C
    clue_mask = 0
    for (r, c) in clues:
        clue_mask |= 1 << (r * C + c)
    sols = []
    for mask in range(1, 1 << N):
        if (mask & clue_mask) != clue_mask:
            continue
        ok = True
        for (r, c), target in clues.items():
            cnt = 1
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                while 0 <= nr < R and 0 <= nc < C and (mask >> (nr * C + nc)) & 1:
                    cnt += 1
                    nr += dr
                    nc += dc
            if cnt != target:
                ok = False
                break
        if not ok:
            continue
        inside = [(r, c) for r in range(R) for c in range(C) if (mask >> (r * C + c)) & 1]
        in_set = set(inside)
        q = deque([inside[0]])
        vis = {inside[0]}
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in in_set and nb not in vis:
                    vis.add(nb)
                    q.append(nb)
        if len(vis) != len(in_set):
            continue
        out_set = {(r, c) for r in range(R) for c in range(C) if (r, c) not in in_set}
        if out_set:
            border_out = [(r, c) for (r, c) in out_set if r == 0 or r == R - 1 or c == 0 or c == C - 1]
            if not border_out:
                continue
            q = deque(border_out)
            vis = set(border_out)
            while q:
                r, c = q.popleft()
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (r + dr, c + dc)
                    if nb in out_set and nb not in vis:
                        vis.add(nb)
                        q.append(nb)
            if len(vis) != len(out_set):
                continue
        pinch = False
        for r in range(R - 1):
            for c in range(C - 1):
                a = (r, c) in in_set
                b = (r, c + 1) in in_set
                d = (r + 1, c) in in_set
                e = (r + 1, c + 1) in in_set
                if (a and e and not b and not d) or (b and d and not a and not e):
                    pinch = True
                    break
            if pinch:
                break
        if pinch:
            continue
        sols.append(sorted(in_set))
    return sols

def main():
    ok = True
    for p in PUZZLES:
        sols = solve_corral(p["rows"], p["cols"], p["clues"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        if len(sols) != 1:
            ok = False
        else:
            print("  Inside cells:", sols[0])
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
