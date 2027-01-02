#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Satogaeri puzzles (each region gets 1 circle slid by exact distance without crossings)."""
from itertools import product

# 4x4 grid cells 0..15. Each region is a list of cells.
# Clues: dict cell -> required move distance (0..3). A circle starts at clue cell and moves in 1 straight orthogonal line of length d to a destination cell.
# Rules:
# 1. Each circle moves from its clue cell by exactly d steps in one cardinal direction (if d==0, stays put).
# 2. All path cells (start..end inclusive) across all circles are pairwise disjoint.
# 3. Every region contains exactly one destination cell.
PUZZLES = [
    {
        "id": "SG-1",
        "regions": [[0, 1, 4, 5], [2, 3, 6, 7], [8, 9, 12, 13], [10, 11, 14, 15]],
        "clues": {14: 2, 0: 3, 11: 1, 13: 3},
    },
    {
        "id": "SG-2",
        "regions": [[0, 4, 8, 12], [1, 2, 5, 6], [3, 7, 11, 15], [9, 10, 13, 14]],
        "clues": {11: 1, 9: 1, 3: 3, 15: 1},
    },
]

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def gen_paths(start: int, dist: int):
    r0, c0 = divmod(start, 4)
    if dist == 0:
        return [(start, (start,))]
    out = []
    for dr, dc in DIRS:
        r1, c1 = r0 + dr * dist, c0 + dc * dist
        if 0 <= r1 < 4 and 0 <= c1 < 4:
            path = tuple((r0 + dr * k) * 4 + (c0 + dc * k) for k in range(dist + 1))
            out.append((path[-1], path))
    return out


def solve(puz):
    reg_of = {}
    for ri, cells in enumerate(puz["regions"]):
        for c in cells:
            reg_of[c] = ri
    clue_items = sorted(puz["clues"].items())
    choices = [gen_paths(cell, d) for cell, d in clue_items]
    sols = []
    for combo in product(*choices):
        used_cells = set()
        used_regs = set()
        ok = True
        for end_c, path in combo:
            if reg_of[end_c] in used_regs:
                ok = False; break
            used_regs.add(reg_of[end_c])
            for cell in path:
                if cell in used_cells:
                    ok = False; break
                used_cells.add(cell)
            if not ok:
                break
        if ok and len(used_regs) == len(puz["regions"]):
            sols.append([end_c for end_c, _ in combo])
    return sols


if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p)
        print(f"{p['id']}: SOLUTIONS={len(sols)} DESTS={sols[0] if sols else None}")
        assert len(sols) == 1, f"{p['id']} not unique: {len(sols)}"
    print("SATOGAERI VERIFIER PASS")
