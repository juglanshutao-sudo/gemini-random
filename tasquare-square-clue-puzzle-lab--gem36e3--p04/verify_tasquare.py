#!/usr/bin/env python3
"""Exhaustive 2^16 uniqueness verifier for both 4x4 Tasquare puzzles."""
from collections import deque

PUZZLES = [
    ("Tasquare-1", {(1,3):1,(2,0):5,(3,1):1,(3,3):1}, [[1,1,0,0],[1,1,0,0],[0,0,0,1],[1,0,0,0]]),
    ("Tasquare-2", {(1,3):5,(3,2):4}, [[0,0,0,1],[0,1,1,0],[0,1,1,0],[0,0,0,0]]),
]

def is_valid(grid, clues):
    N = 4
    seen = [[False]*N for _ in range(N)]
    comp_id = [[-1]*N for _ in range(N)]
    sizes, whites, cid = [], [], 0
    for r in range(N):
        for c in range(N):
            if grid[r][c] == 0:
                whites.append((r, c))
            elif not seen[r][c]:
                q = deque([(r, c)]); seen[r][c] = True; comp = []
                while q:
                    rr, cc = q.popleft(); comp.append((rr, cc)); comp_id[rr][cc] = cid
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        nr, nc = rr+dr, cc+dc
                        if 0<=nr<N and 0<=nc<N and grid[nr][nc]==1 and not seen[nr][nc]:
                            seen[nr][nc] = True; q.append((nr, nc))
                rs = [x[0] for x in comp]; cs = [x[1] for x in comp]
                h = max(rs)-min(rs)+1; w = max(cs)-min(cs)+1
                if h != w or len(comp) != h*w: return False
                sizes.append(len(comp)); cid += 1
    if not whites: return False
    ws = {whites[0]}; q = deque([whites[0]])
    while q:
        rr, cc = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = rr+dr, cc+dc
            if 0<=nr<N and 0<=nc<N and grid[nr][nc]==0 and (nr, nc) not in ws:
                ws.add((nr, nc)); q.append((nr, nc))
    if len(ws) != len(whites): return False
    for (r, c), target in clues.items():
        if grid[r][c] != 0: return False
        adj = {comp_id[r+dr][c+dc] for dr, dc in ((-1,0),(1,0),(0,-1),(0,1))
               if 0<=r+dr<N and 0<=c+dc<N and grid[r+dr][c+dc]==1}
        if sum(sizes[i] for i in adj) != target: return False
    return True

if __name__ == "__main__":
    for name, clues, expected in PUZZLES:
        sols = []
        for mask in range(1 << 16):
            g = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
            if any(g[r][c] == 1 for r, c in clues): continue
            if is_valid(g, clues):
                sols.append(g)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"{name} solution mismatch"
        print(f"[PASS] {name}: unique solution verified (2^16 exhaustive)")
