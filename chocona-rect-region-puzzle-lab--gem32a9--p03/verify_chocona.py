#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for P03 Chocona 4x4 puzzles."""
from collections import deque
import sys

PUZZLES = [
    {
        "name": "Chocona Puzzle 1",
        "regions": [[0, 0, 1, 1], [0, 2, 2, 1], [3, 2, 4, 4], [3, 3, 4, 5]],
        "clues": {0: 2, 1: 3, 2: 2, 3: 0, 4: 0, 5: 0},
        "expected": [[1, 0, 1, 1], [1, 0, 1, 1], [0, 1, 0, 0], [0, 0, 0, 0]],
    },
    {
        "name": "Chocona Puzzle 2",
        "regions": [[0, 1, 1, 2], [0, 0, 2, 2], [3, 3, 4, 2], [3, 4, 4, 5]],
        "clues": {0: 3, 1: 2, 2: 2, 3: 0, 4: 0, 5: 0},
        "expected": [[1, 1, 1, 0], [1, 1, 1, 0], [0, 0, 0, 1], [0, 0, 0, 0]],
    },
]


def solve(regions, clues):
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
        ok = True
        for rid, req in clues.items():
            if sum(g[r][c] for r in range(4) for c in range(4) if regions[r][c] == rid) != req:
                ok = False
                break
        if not ok:
            continue
        vis = [[False] * 4 for _ in range(4)]
        for r in range(4):
            for c in range(4):
                if g[r][c] == 1 and not vis[r][c]:
                    q = deque([(r, c)])
                    vis[r][c] = True
                    comp = []
                    while q:
                        cr, cc = q.popleft()
                        comp.append((cr, cc))
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nr, nc = cr + dr, cc + dc
                            if 0 <= nr < 4 and 0 <= nc < 4 and g[nr][nc] == 1 and not vis[nr][nc]:
                                vis[nr][nc] = True
                                q.append((nr, nc))
                    rs = [p[0] for p in comp]
                    cs = [p[1] for p in comp]
                    if len(comp) != (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1):
                        ok = False
                        break
            if not ok:
                break
        if ok:
            sols.append(g)
    return sols


def main() -> int:
    for p in PUZZLES:
        sols = solve(p["regions"], p["clues"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["expected"], f"{p['name']} solution mismatch"
        print(f"{p['name']}: SOLUTIONS=1 VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
