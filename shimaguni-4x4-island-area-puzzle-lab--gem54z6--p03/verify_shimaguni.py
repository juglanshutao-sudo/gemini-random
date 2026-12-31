#!/usr/bin/env python3
"""Exact exhaustive verifier (2^16 grids) for 4x4 Shimaguni (Island Country) puzzles."""
from collections import deque

PUZZLES = {
    "SG-1": {
        "regions": [
            0, 0, 0, 1,
            0, 2, 1, 1,
            2, 2, 3, 1,
            2, 3, 3, 3,
        ],
        "clues": {0: 3, 1: 1, 2: 2},
    },
    "SG-2": {
        "regions": [
            0, 0, 1, 1,
            0, 0, 2, 1,
            3, 2, 2, 1,
            3, 3, 2, 2,
        ],
        "clues": {0: 2, 1: 3, 3: 1},
    },
}


def solve_shimaguni(reg_grid, clues):
    regions = {}
    for i, r in enumerate(reg_grid):
        regions.setdefault(r, []).append(i)
    adj_reg = set()
    for i in range(16):
        r, c = divmod(i, 4)
        for dr, dc in ((0, 1), (1, 0)):
            nr, nc = r + dr, c + dc
            if nr < 4 and nc < 4:
                j = nr * 4 + nc
                if reg_grid[i] != reg_grid[j]:
                    a, b = reg_grid[i], reg_grid[j]
                    adj_reg.add((min(a, b), max(a, b)))
    sols = []
    for mask in range(1 << 16):
        ok = True
        for i in range(16):
            if not ((mask >> i) & 1):
                continue
            r, c = divmod(i, 4)
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if nr < 4 and nc < 4:
                    j = nr * 4 + nc
                    if ((mask >> j) & 1) and reg_grid[i] != reg_grid[j]:
                        ok = False
                        break
            if not ok:
                break
        if not ok:
            continue
        sizes = {}
        for rid, cells in regions.items():
            sh = [u for u in cells if (mask >> u) & 1]
            if not sh:
                ok = False
                break
            if rid in clues and len(sh) != clues[rid]:
                ok = False
                break
            sh_set = set(sh)
            q = deque([sh[0]])
            seen = {sh[0]}
            while q:
                u = q.popleft()
                r, c = divmod(u, 4)
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr * 4 + nc
                        if v in sh_set and v not in seen:
                            seen.add(v)
                            q.append(v)
            if len(seen) != len(sh):
                ok = False
                break
            sizes[rid] = len(sh)
        if not ok:
            continue
        if any(sizes[a] == sizes[b] for a, b in adj_reg):
            continue
        sols.append(mask)
    return sols


if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve_shimaguni(puz["regions"], puz["clues"])
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        shaded = [i for i in range(16) if (sols[0] >> i) & 1]
        print(f"{pid}: SOLUTIONS={len(sols)} shaded={shaded}")
