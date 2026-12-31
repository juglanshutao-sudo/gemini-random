#!/usr/bin/env python3
"""Exact verifier for 4x4 Ring-Ring puzzles (RR-1, RR-2)."""

PUZZLES = {
    "RR-1": {"blacks": [(2, 0), (2, 1), (3, 0), (3, 1), (3, 2), (3, 3)]},
    "RR-2": {"blacks": [(0, 2), (0, 3), (1, 2), (1, 3), (2, 0), (3, 0)]},
}

def all_rectangles():
    rects = []
    for r1 in range(4):
        for r2 in range(r1 + 1, 4):
            for c1 in range(4):
                for c2 in range(c1 + 1, 4):
                    cells, corners, hedges, vedges = set(), {(r1,c1),(r1,c2),(r2,c1),(r2,c2)}, set(), set()
                    for c in range(c1, c2):
                        hedges.add((r1, c)); hedges.add((r2, c))
                    for r in range(r1, r2):
                        vedges.add((r, c1)); vedges.add((r, c2))
                    for c in range(c1, c2 + 1):
                        cells.add((r1, c)); cells.add((r2, c))
                    for r in range(r1, r2 + 1):
                        cells.add((r, c1)); cells.add((r, c2))
                    rects.append((r1, c1, r2, c2, cells, corners, hedges, vedges))
    return rects

def solve(blacks):
    bset = set(blacks)
    target = {(r, c) for r in range(4) for c in range(4) if (r, c) not in bset}
    rects = [rc for rc in all_rectangles() if not (rc[4] & bset)]
    sols = []
    def bt(idx, uh, uv, uc, ucells, chosen):
        if ucells == target:
            sols.append([rects[i][:4] for i in chosen])
            return
        for i in range(idx, len(rects)):
            r1, c1, r2, c2, cells, corners, hedges, vedges = rects[i]
            if (uh & hedges) or (uv & vedges) or (uc & cells) or (corners & ucells):
                continue
            bt(i + 1, uh | hedges, uv | vedges, uc | corners, ucells | cells, chosen + [i])
    bt(0, set(), set(), set(), set(), [])
    return sols

if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve(puz["blacks"])
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        print(f"{pid}: SOLUTIONS={len(sols)} rects={sols[0]} blacks={len(puz['blacks'])}")
