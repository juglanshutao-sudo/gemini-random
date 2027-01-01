#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Tapa-Like Loop 4x4 (cell-loop) puzzles."""
from collections import deque

CW8 = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]

def tapa_signature(mask, r, c):
    ring = [1 if (0 <= r+dr < 4 and 0 <= c+dc < 4 and ((mask >> ((r+dr)*4+(c+dc))) & 1)) else 0 for dr, dc in CW8]
    if sum(ring) == 0: return (0,)
    if sum(ring) == 8: return (8,)
    z = ring.index(0)
    rot = ring[z:] + ring[:z]
    runs, cur = [], 0
    for x in rot:
        if x: cur += 1
        elif cur: runs.append(cur); cur = 0
    if cur: runs.append(cur)
    return tuple(sorted(runs))

def is_simple_cell_loop(mask):
    cells = [i for i in range(16) if (mask >> i) & 1]
    if len(cells) < 4: return False
    adj = {}
    for u in cells:
        ur, uc = divmod(u, 4); nb = []
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = ur + dr, uc + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and ((mask >> (nr*4+nc)) & 1):
                nb.append(nr*4+nc)
        if len(nb) != 2: return False
        adj[u] = nb
    vis = {cells[0]}; q = deque([cells[0]])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in vis: vis.add(v); q.append(v)
    return len(vis) == len(cells)

def solve_tapaloop(clues):
    sols = []
    for mask in range(1 << 16):
        if any((mask >> idx) & 1 for idx in clues): continue
        if not is_simple_cell_loop(mask): continue
        if all(tapa_signature(mask, *divmod(idx, 4)) == sig for idx, sig in clues.items()):
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

PUZZLES = {
    "TL-1": {0: (0,), 1: (1,)},
    "TL-2": {5: (6,), 6: (1, 5)},
}

if __name__ == "__main__":
    for pid, cl in PUZZLES.items():
        sols = solve_tapaloop(cl)
        print(f"{pid}: SOLUTIONS={len(sols)} LOOP={sols[0] if sols else []}")
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
