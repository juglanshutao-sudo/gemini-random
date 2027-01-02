#!/usr/bin/env python3
"""Exact backtracking verifier for Pentominous 4x5 puzzles (Batch 112, P04)."""

PENT_RAW = {'F': [(0, 1), (0, 2), (1, 0), (1, 1), (2, 1)], 'I': [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)], 'L': [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1)], 'N': [(0, 1), (1, 1), (2, 0), (2, 1), (3, 0)], 'P': [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0)], 'T': [(0, 0), (0, 1), (0, 2), (1, 1), (2, 1)], 'U': [(0, 0), (0, 2), (1, 0), (1, 1), (1, 2)], 'V': [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)], 'W': [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2)], 'X': [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)], 'Y': [(0, 1), (1, 0), (1, 1), (2, 1), (3, 1)], 'Z': [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)]}

def all_orientations(cells):
    orients = set()
    for sx in (1, -1):
        for sy in (1, -1):
            for sw in (False, True):
                pts = [(sx * (c if sw else r), sy * (r if sw else c)) for r, c in cells]
                mr, mc = min(p[0] for p in pts), min(p[1] for p in pts)
                orients.add(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return sorted(orients)

BY_FIRST = [[] for _ in range(20)]
for letter, cells in PENT_RAW.items():
    for ori in all_orientations(cells):
        maxr, maxc = max(r for r, _ in ori), max(c for _, c in ori)
        for r0 in range(4 - maxr):
            for c0 in range(5 - maxc):
                mask = adj = 0
                pts = [(r0 + r, c0 + c) for r, c in ori]
                for r, c in pts: mask |= 1 << (r * 5 + c)
                for r, c in pts:
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 4 and 0 <= nc < 5: adj |= 1 << (nr * 5 + nc)
                adj &= ~mask
                lsb = (mask & -mask).bit_length() - 1
                BY_FIRST[lsb].append((letter, mask, adj))

def solve(clues):
    sols = []
    def dfs(used, chosen):
        if len(sols) > 2: return
        if used == (1 << 20) - 1: sols.append(list(chosen)); return
        rem = (~used) & ((1 << 20) - 1)
        first = (rem & -rem).bit_length() - 1
        for lt, m, adj in BY_FIRST[first]:
            if used & m: continue
            if any(((m >> ci) & 1) and cl != lt for ci, cl in clues.items()): continue
            if any(pl == lt and (padj & m) for pl, _, padj in chosen): continue
            chosen.append((lt, m, adj)); dfs(used | m, chosen); chosen.pop()
    dfs(0, [])
    return sols

PUZZLES = [{'id': 'PM-1', 'clues': {2: 'U', 19: 'L', 5: 'V'}}, {'id': 'PM-2', 'clues': {8: 'P', 10: 'U', 17: 'U'}}]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["clues"])
        assert len(sols) == 1, f"{p['id']} expected 1, got {len(sols)}"
        print(f"{p['id']}: SOLUTIONS={len(sols)} SHAPES={[x[0] for x in sols[0]]}")
