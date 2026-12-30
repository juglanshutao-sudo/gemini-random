#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Batch 49 P04 Statue Park 4x4 (L3 + I3) puzzles."""
PUZZLES = [
    {
        "id": "SP-1",
        "clues": {(1, 0): 1, (3, 1): 0, (0, 1): 1, (3, 3): 1, (3, 0): 0},
        "black": {(0, 0), (0, 1), (1, 0), (1, 3), (2, 3), (3, 3)},
    },
    {
        "id": "SP-2",
        "clues": {(2, 1): 0, (2, 2): 0, (0, 3): 1, (1, 1): 1, (2, 0): 1},
        "black": {(0, 3), (1, 0), (1, 1), (1, 3), (2, 0), (2, 3)},
    },
]

def orientations(shape):
    res = set()
    for fx in (1, -1):
        for rot in range(4):
            pts = []
            for r, c in shape:
                nr, nc = r, c * fx
                for _ in range(rot): nr, nc = nc, -nr
                pts.append((nr, nc))
            mr, mc = min(r for r,_ in pts), min(c for _,c in pts)
            res.add(tuple(sorted((r-mr, c-mc) for r,c in pts)))
    return sorted(res)

def placements(shape):
    out = []
    for ori in orientations(shape):
        maxr = max(r for r,_ in ori); maxc = max(c for _,c in ori)
        for dr in range(4-maxr):
            for dc in range(4-maxc):
                out.append(frozenset((r+dr, c+dc) for r,c in ori))
    return out

L3 = placements([(0,0),(1,0),(1,1)])
I3 = placements([(0,0),(0,1),(0,2)])
valid = []
for p1 in L3:
    for p2 in I3:
        if p1 & p2: continue
        if any((r+dr, c+dc) in p2 for r,c in p1 for dr,dc in ((1,0),(-1,0),(0,1),(0,-1))): continue
        blk = p1 | p2
        wht = {(r,c) for r in range(4) for c in range(4) if (r,c) not in blk}
        start = next(iter(wht))
        q, vis = [start], {start}
        while q:
            cr, cc = q.pop()
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                nb = (cr+dr, cc+dc)
                if nb in wht and nb not in vis: vis.add(nb); q.append(nb)
        if len(vis) == len(wht):
            valid.append(blk)

for pz in PUZZLES:
    sols = [b for b in valid if all(((pos in b) == bool(v)) for pos, v in pz["clues"].items())]
    assert len(sols) == 1, f"{pz['id']}: expected 1 solution, found {len(sols)}"
    assert sols[0] == pz["black"], f"{pz['id']}: recorded solution mismatch"
    print(f"PASS {pz['id']}: SOLUTIONS=1, black_cells={len(sols[0])}")
