#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for P03 Heyawake puzzles."""
from collections import deque

PUZZLES = [
    ("Puzzle #1", [[0,0,1,1,2],[0,0,1,1,2],[3,3,4,4,2],[3,3,5,6,6],[7,7,5,6,6]], {0:0, 4:1, 5:1, 6:1}),
    ("Puzzle #2", [[0,0,1,2,2],[0,0,1,2,2],[3,3,1,4,4],[5,6,6,4,4],[5,7,7,8,8]], {3:1, 6:1, 7:1}),
]

def solve_all(rooms, clues, limit=3):
    R, C = 5, 5
    rcells = {}
    for r in range(R):
        for c in range(C):
            rcells.setdefault(rooms[r][c], []).append((r, c))
    grid = [[-1]*C for _ in range(R)]
    sols = []
    def white_conn():
        ws = [(r,c) for r in range(R) for c in range(C) if grid[r][c]==0]
        if not ws: return True
        vis = {ws[0]}; q = deque([ws[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0<=nr<R and 0<=nc<C and grid[nr][nc]==0 and (nr,nc) not in vis:
                    vis.add((nr,nc)); q.append((nr,nc))
        return len(vis) == len(ws)
    def bt(idx):
        if len(sols) >= limit: return
        if idx == R*C:
            for rm, req in clues.items():
                if sum(grid[r][c] for r,c in rcells[rm]) != req: return
            if white_conn(): sols.append([row[:] for row in grid])
            return
        r, c = divmod(idx, C); rm = rooms[r][c]
        for v in (0, 1):
            if v == 1 and ((r>0 and grid[r-1][c]==1) or (c>0 and grid[r][c-1]==1)): continue
            grid[r][c] = v; ok = True
            if rm in clues:
                req = clues[rm]
                b = sum(1 for rr,cc in rcells[rm] if grid[rr][cc]==1)
                u = sum(1 for rr,cc in rcells[rm] if grid[rr][cc]==-1)
                if b > req or b + u < req: ok = False
            if ok and v == 0:
                seen = [rm]; cc = c-1
                while cc >= 0 and grid[r][cc] == 0:
                    if rooms[r][cc] != seen[-1]:
                        seen.append(rooms[r][cc])
                        if len(seen) >= 3: ok = False; break
                    cc -= 1
                if ok:
                    seen = [rm]; rr = r-1
                    while rr >= 0 and grid[rr][c] == 0:
                        if rooms[rr][c] != seen[-1]:
                            seen.append(rooms[rr][c])
                            if len(seen) >= 3: ok = False; break
                        rr -= 1
            if ok: bt(idx+1)
            grid[r][c] = -1
    bt(0)
    return sols

if __name__ == "__main__":
    for name, rooms, clues in PUZZLES:
        sols = solve_all(rooms, clues, limit=3)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"PASS {name}: SOLUTIONS == {len(sols)}")
