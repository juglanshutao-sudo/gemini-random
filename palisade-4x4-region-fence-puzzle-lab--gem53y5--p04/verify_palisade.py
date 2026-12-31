#!/usr/bin/env python3
"""Exact exhaustive verifier over all 117 4-tetromino partitions for 4x4 Palisade puzzles (PL-1, PL-2)."""

PUZZLES = {
    "PL-1": {"clues": {6: 2, 7: 3, 10: 3, 14: 2}},
    "PL-2": {"clues": {8: 2, 10: 2, 12: 3, 13: 2, 14: 3}},
}

def all_partitions():
    tets, seen_sets = [], set()
    def grow(cells):
        if len(cells) == 4:
            fs = frozenset(cells)
            if fs not in seen_sets:
                seen_sets.add(fs)
                tets.append(sum(1 << c for c in cells))
            return
        nbrs = set()
        for u in cells:
            r, c = divmod(u, 4)
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr*4+nc
                    if v not in cells: nbrs.add(v)
        for v in nbrs:
            grow(cells | {v})
    for i in range(16):
        grow({i})
    by_first = {i: [] for i in range(16)}
    for t in tets:
        by_first[(t & -t).bit_length() - 1].append(t)
    parts = []
    def cover(used, chosen):
        if used == 0xFFFF:
            parts.append(tuple(chosen))
            return
        rem = (~used) & 0xFFFF
        lsb = (rem & -rem).bit_length() - 1
        for t in by_first[lsb]:
            if (used & t) == 0:
                cover(used | t, chosen + [t])
    cover(0, [])
    return parts

def border_counts(part):
    rid = [0] * 16
    for idx, t in enumerate(part):
        for i in range(16):
            if (t >> i) & 1: rid[i] = idx
    cnts = [0] * 16
    for r in range(4):
        for c in range(4):
            u = r*4+c
            b = 0
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r+dr, c+dc
                if not (0 <= nr < 4 and 0 <= nc < 4) or rid[nr*4+nc] != rid[u]:
                    b += 1
            cnts[u] = b
    return cnts

def solve(clues):
    parts = all_partitions()
    return [p for p in parts if all(border_counts(p)[k] == v for k, v in clues.items())]

if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve(puz["clues"])
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        print(f"{pid}: SOLUTIONS={len(sols)} regions={sols[0]} clues={puz['clues']}")
