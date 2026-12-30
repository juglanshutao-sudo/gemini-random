#!/usr/bin/env python3
"""Exact verifier for 4x4 Shakashaka puzzles (axis-aligned & 45-deg white rectangles)."""
from collections import deque

STATE_TRIS = {-1: (), 0: (0,1,2,3), 1: (1,2), 2: (2,3), 3: (0,3), 4: (0,1)}

def tri_verts(r, c, t):
    C = (r + 0.5, c + 0.5)
    if t == 0: return ((r, c), (r, c + 1), C)
    if t == 1: return ((r, c + 1), (r + 1, c + 1), C)
    if t == 2: return ((r + 1, c + 1), (r + 1, c), C)
    return ((r + 1, c), (r, c), C)

def check_shakashaka(grid, clues):
    R, C = len(grid), len(grid[0])
    for (r, c), need in clues.items():
        if need is None: continue
        cnt = sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=r+dr<R and 0<=c+dc<C and grid[r+dr][c+dc] in (1,2,3,4))
        if cnt != need: return False
    white = {(r, c, t) for r in range(R) for c in range(C) for t in STATE_TRIS[grid[r][c]]}
    vis = set()
    for node in white:
        if node in vis: continue
        comp, q = [], deque([node]); vis.add(node)
        while q:
            r, c, t = q.popleft(); comp.append((r, c, t))
            for nt in ((t-1)%4, (t+1)%4):
                nb = (r, c, nt)
                if nb in white and nb not in vis: vis.add(nb); q.append(nb)
            nb = (r-1,c,2) if t==0 and r>0 else ((r,c+1,3) if t==1 and c+1<C else ((r+1,c,0) if t==2 and r+1<R else ((r,c-1,1) if t==3 and c>0 else None)))
            if nb and nb in white and nb not in vis: vis.add(nb); q.append(nb)
        area = 0.25 * len(comp)
        xs, ys, us, vs = [], [], [], []
        for r, c, t in comp:
            for x, y in tri_verts(r, c, t):
                xs.append(x); ys.append(y); us.append(x+y); vs.append(x-y)
        if abs(area - (max(xs)-min(xs))*(max(ys)-min(ys))) > 1e-9 and abs(area - 0.5*(max(us)-min(us))*(max(vs)-min(vs))) > 1e-9:
            return False
    return True

def solve_shakashaka(R, C, clues):
    white_cells = [(r, c) for r in range(R) for c in range(C) if (r, c) not in clues]
    grid = [[-1 if (r, c) in clues else 0 for c in range(C)] for r in range(R)]
    clue_adj = {ck: [(ck[0]+dr, ck[1]+dc) for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=ck[0]+dr<R and 0<=ck[1]+dc<C and (ck[0]+dr, ck[1]+dc) not in clues] for ck, v in clues.items() if v is not None}
    adj_set = {x for v in clue_adj.values() for x in v}
    ordered = [p for p in white_cells if p in adj_set] + [p for p in white_cells if p not in adj_set]
    pos_idx = {p: i for i, p in enumerate(ordered)}
    clue_last = {ck: max(pos_idx[p] for p in v) if v else -1 for ck, v in clue_adj.items()}
    sols = []
    def bt(idx):
        if len(sols) >= 2: return
        if idx == len(ordered):
            if check_shakashaka(grid, clues): sols.append([row[:] for row in grid])
            return
        r, c = ordered[idx]
        for st in (0, 1, 2, 3, 4):
            grid[r][c] = st
            ok = True
            for ck, need in clues.items():
                if need is None: continue
                if clue_last[ck] == idx:
                    if sum(1 for (ar, ac) in clue_adj[ck] if grid[ar][ac] > 0) != need:
                        ok = False; break
                elif idx < clue_last[ck]:
                    cnt = sum(1 for (ar, ac) in clue_adj[ck] if pos_idx[(ar, ac)] <= idx and grid[ar][ac] > 0)
                    rem = sum(1 for (ar, ac) in clue_adj[ck] if pos_idx[(ar, ac)] > idx)
                    if cnt > need or cnt + rem < need:
                        ok = False; break
            if ok: bt(idx + 1)
        grid[r][c] = 0
    bt(0)
    return sols

PUZZLES = [
    ("Shakashaka-1",
     {(0,0):0,(0,3):0,(1,0):1,(1,3):1,(2,3):1,(3,1):1,(3,2):1,(3,3):0},
     [[-1,0,0,-1],[-1,1,2,-1],[0,4,3,-1],[0,-1,-1,-1]]),
    ("Shakashaka-2",
     {(0,2):1,(0,3):0,(1,2):2,(2,0):1,(2,1):2,(3,0):0},
     [[1,2,-1,-1],[4,3,-1,0],[-1,-1,1,2],[-1,0,4,3]]),
]

if __name__ == "__main__":
    for name, clues, expected in PUZZLES:
        sols = solve_shakashaka(4, 4, clues)
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"{name}: solution mismatch"
        print(f"[PASS] {name}: unique Shakashaka solution verified")
