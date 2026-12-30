#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for P04 Spiral Galaxies puzzles."""
from collections import deque

PUZZLES = [
    ("Puzzle #1", [(2,3),(1,1),(2,8),(5,5),(6,2),(7,8),(5,9),(9,4)]),
    ("Puzzle #2", [(5,5),(2,2),(1,7),(3,8),(7,1),(7,9),(8,3),(7,7),(9,6)]),
]

def solve_all(dots, limit=3):
    R, C, K = 5, 5, len(dots)
    owner = [[-1]*C for _ in range(R)]
    for i, (dr2, dc2) in enumerate(dots):
        rs = [dr2//2] if dr2%2==1 else [dr2//2-1, dr2//2]
        cs = [dc2//2] if dc2%2==1 else [dc2//2-1, dc2//2]
        for r in rs:
            for c in cs:
                assert owner[r][c] == -1
                owner[r][c] = i
    unassigned = [(r,c) for r in range(R) for c in range(C) if owner[r][c] == -1]
    sols = []
    def conn():
        for i in range(K):
            cells = [(r,c) for r in range(R) for c in range(C) if owner[r][c]==i]
            if not cells: return False
            vis = {cells[0]}; q = deque([cells[0]])
            while q:
                r, c = q.popleft()
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nr, nc = r+dr, c+dc
                    if 0<=nr<R and 0<=nc<C and owner[nr][nc]==i and (nr,nc) not in vis:
                        vis.add((nr,nc)); q.append((nr,nc))
            if len(vis) != len(cells): return False
        return True
    def bt(idx):
        if len(sols) >= limit: return
        while idx < len(unassigned) and owner[unassigned[idx][0]][unassigned[idx][1]] != -1:
            idx += 1
        if idx == len(unassigned):
            if conn(): sols.append([r[:] for r in owner])
            return
        r, c = unassigned[idx]
        for i, (dr2, dc2) in enumerate(dots):
            sr, sc = dr2 - 1 - r, dc2 - 1 - c
            if 0 <= sr < R and 0 <= sc < C and ((sr == r and sc == c) or owner[sr][sc] == -1):
                owner[r][c] = i; owner[sr][sc] = i
                bt(idx + 1)
                owner[r][c] = -1; owner[sr][sc] = -1
    bt(0)
    return sols

if __name__ == "__main__":
    for name, dots in PUZZLES:
        sols = solve_all(dots, limit=3)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"PASS {name}: SOLUTIONS == {len(sols)}")
