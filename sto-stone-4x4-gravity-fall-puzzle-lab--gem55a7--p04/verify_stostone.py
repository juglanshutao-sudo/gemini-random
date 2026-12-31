#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for Sto-Stone 4x4 puzzles (SS-1 & SS-2)."""
from collections import deque

PUZZLES = [
    {
        "id": "SS-1",
        "regions": [0, 0, 0, 1, 0, 2, 1, 1, 2, 2, 3, 1, 2, 3, 3, 3],
        "clues": {0: 2, 1: 2, 2: 2, 3: 2},
        "expected": [0, 1, 6, 7, 8, 9, 14, 15],
    },
    {
        "id": "SS-2",
        "regions": [0, 1, 1, 1, 0, 0, 2, 1, 3, 0, 2, 2, 3, 3, 3, 2],
        "clues": {0: 2, 1: 2, 2: 2, 3: 2},
        "expected": [2, 3, 4, 5, 10, 11, 12, 13],
    },
]

def solve_stostone(regions, clues):
    reg_cells = {r: [i for i in range(16) if regions[i] == r] for r in set(regions)}
    sols = []
    for mask in range(1, 1 << 16):
        if bin(mask).count("1") != 8:
            continue
        if any(sum((mask >> (r * 4 + c)) & 1 for r in range(4)) != 2 for c in range(4)):
            continue
        ok = True
        stones = {}
        for rid, cells in reg_cells.items():
            sc = [i for i in cells if (mask >> i) & 1]
            if not sc or (clues.get(rid) is not None and len(sc) != clues[rid]):
                ok = False
                break
            sset = set(sc)
            q = deque([sc[0]])
            vis = {sc[0]}
            while q:
                u = q.popleft()
                ur, uc = divmod(u, 4)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = ur + dr, uc + dc
                    if 0 <= nr < 4 and 0 <= nc < 4 and (nr * 4 + nc) in sset and (nr * 4 + nc) not in vis:
                        vis.add(nr * 4 + nc)
                        q.append(nr * 4 + nc)
            if len(vis) != len(sset):
                ok = False
                break
            stones[rid] = sset
        if not ok:
            continue
        for i in range(16):
            if not ((mask >> i) & 1):
                continue
            r, c = divmod(i, 4)
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if nr < 4 and nc < 4:
                    j = nr * 4 + nc
                    if ((mask >> j) & 1) and regions[i] != regions[j]:
                        ok = False
                        break
            if not ok:
                break
        if not ok:
            continue
        cur = {rid: set(s) for rid, s in stones.items()}
        moved = True
        while moved:
            moved = False
            for rid in sorted(cur):
                s = cur[rid]
                others = set().union(*(v for k, v in cur.items() if k != rid))
                can = True
                nxt = set()
                for cell in s:
                    r, c = divmod(cell, 4)
                    if r + 1 >= 4 or ((r + 1) * 4 + c) in others:
                        can = False
                        break
                    nxt.add((r + 1) * 4 + c)
                if can:
                    cur[rid] = nxt
                    moved = True
        if set().union(*cur.values()) == {8, 9, 10, 11, 12, 13, 14, 15}:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_stostone(p["regions"], p["clues"])
        print(f"{p['id']}: SOLUTIONS={len(sols)} sol={sols[0] if sols else None}")
        assert len(sols) == 1 and sols[0] == p["expected"]
    print("P04 STO-STONE VERIFY PASS")
