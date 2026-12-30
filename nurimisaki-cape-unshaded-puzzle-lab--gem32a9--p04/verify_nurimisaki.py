#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for P04 Nurimisaki 4x4 puzzles."""
from collections import deque
import sys

PUZZLES = [
    {
        "name": "Nurimisaki Puzzle 1",
        "clues": {(0, 1): 2, (2, 1): 2, (3, 0): 4},
        "expected": [[1, 0, 0, 1], [1, 1, 0, 0], [1, 0, 1, 0], [0, 0, 0, 0]],
    },
    {
        "name": "Nurimisaki Puzzle 2",
        "clues": {(0, 3): 4, (1, 0): 2, (3, 0): 4},
        "expected": [[1, 1, 1, 0], [0, 0, 1, 0], [1, 0, 1, 0], [0, 0, 0, 0]],
    },
]


def solve(clues):
    sols = []
    clue_set = set(clues.keys())
    for mask in range(1 << 16):
        g = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(g[r][c] != 0 for (r, c) in clue_set):
            continue
        ok = True
        for r in range(3):
            for c in range(3):
                s = g[r][c] + g[r][c + 1] + g[r + 1][c] + g[r + 1][c + 1]
                if s == 0 or s == 4:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        unshaded = [(r, c) for r in range(4) for c in range(4) if g[r][c] == 0]
        if not unshaded:
            continue
        capes = {}
        for r, c in unshaded:
            nbrs = [
                (r + dr, c + dc)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if 0 <= r + dr < 4 and 0 <= c + dc < 4 and g[r + dr][c + dc] == 0
            ]
            if len(nbrs) == 1:
                dr, dc = nbrs[0][0] - r, nbrs[0][1] - c
                ln = 1
                nr, nc = r + dr, c + dc
                while 0 <= nr < 4 and 0 <= nc < 4 and g[nr][nc] == 0:
                    ln += 1
                    nr += dr
                    nc += dc
                capes[(r, c)] = ln
        if set(capes.keys()) != clue_set or any(capes[k] != v for k, v in clues.items()):
            continue
        vis = {unshaded[0]}
        q = deque([unshaded[0]])
        while q:
            cr, cc = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and g[nr][nc] == 0 and (nr, nc) not in vis:
                    vis.add((nr, nc))
                    q.append((nr, nc))
        if len(vis) == len(unshaded):
            sols.append(g)
    return sols


def main() -> int:
    for p in PUZZLES:
        sols = solve(p["clues"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["expected"], f"{p['name']} solution mismatch"
        print(f"{p['name']}: SOLUTIONS=1 VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
