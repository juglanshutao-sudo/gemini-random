#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for Fobidoshi 4x4 puzzles (FB-1 & FB-2)."""
from collections import deque

PUZZLES = [
    {
        "id": "FB-1",
        "walls": [1, 2, 11, 14],
        "givens": [9, 12, 13],
        "target": 7,
        "expected": [3, 6, 7, 9, 10, 12, 13],
    },
    {
        "id": "FB-2",
        "walls": [0, 1, 10, 15],
        "givens": [8, 9, 12],
        "target": 7,
        "expected": [2, 3, 5, 6, 8, 9, 12],
    },
]

def solve_fobidoshi(walls, givens, target):
    sols = []
    wall_set, given_set = set(walls), set(givens)
    for mask in range(1, 1 << 16):
        if bin(mask).count("1") != target:
            continue
        if any((mask >> w) & 1 for w in wall_set):
            continue
        if any(not ((mask >> g) & 1) for g in given_set):
            continue
        ok = True
        for r in range(4):
            for c in range(2):
                if all((mask >> (r * 4 + c + k)) & 1 for k in range(3)):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        for c in range(4):
            for r in range(2):
                if all((mask >> ((r + k) * 4 + c)) & 1 for k in range(3)):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        cells = [i for i in range(16) if (mask >> i) & 1]
        cset = set(cells)
        q = deque([cells[0]])
        vis = {cells[0]}
        while q:
            u = q.popleft()
            ur, uc = divmod(u, 4)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = ur + dr, uc + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr * 4 + nc) in cset and (nr * 4 + nc) not in vis:
                    vis.add(nr * 4 + nc)
                    q.append(nr * 4 + nc)
        if len(vis) == len(cset):
            sols.append(cells)
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_fobidoshi(p["walls"], p["givens"], p["target"])
        print(f"{p['id']}: SOLUTIONS={len(sols)} sol={sols[0] if sols else None}")
        assert len(sols) == 1 and sols[0] == p["expected"]
    print("P03 FOBIDOSHI VERIFY PASS")
