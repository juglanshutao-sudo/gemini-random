#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for 4x4 Stostone puzzles."""
from collections import deque

def verify_stostone(rooms, clues):
    sols = []
    for bits in range(1 << 16):
        g = [[(bits >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(sum(g[r][c] for r in range(4)) != 2 for c in range(4)): continue
        ok = True
        for r in range(4):
            for c in range(4):
                if g[r][c]:
                    if r+1<4 and g[r+1][c] and rooms[r][c]!=rooms[r+1][c]: ok=False; break
                    if c+1<4 and g[r][c+1] and rooms[r][c]!=rooms[r][c+1]: ok=False; break
            if not ok: break
        if not ok: continue
        by_r = {}
        for r in range(4):
            for c in range(4):
                by_r.setdefault(rooms[r][c], [])
                if g[r][c]: by_r[rooms[r][c]].append((r,c))
        for rid, cells in by_r.items():
            if not cells or (clues.get(rid) is not None and len(cells)!=clues[rid]): ok=False; break
            vis={cells[0]}; q=deque([cells[0]])
            while q:
                rr,cc=q.popleft()
                for dr,dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    if (rr+dr,cc+dc) in cells and (rr+dr,cc+dc) not in vis: vis.add((rr+dr,cc+dc)); q.append((rr+dr,cc+dc))
            if len(vis)!=len(cells): ok=False; break
        if ok:
            sols.append(g)
            if len(sols) >= 2: break
    return sols

PUZZLES = [
    ("Stostone-1", [[0,0,0,1],[0,2,2,1],[3,2,2,1],[3,3,4,4]], {0:3,1:1,2:1,3:2,4:1},
     [[1,1,1,0],[0,0,0,1],[0,0,1,0],[1,1,0,1]]),
    ("Stostone-2", [[0,0,1,1],[0,2,1,3],[2,2,3,3],[4,4,4,3]], {0:1,1:1,2:1,3:2,4:3},
     [[1,0,1,0],[0,1,0,1],[0,0,0,1],[1,1,1,0]]),
]

if __name__ == "__main__":
    for name, rooms, clues, exp in PUZZLES:
        sols = verify_stostone(rooms, clues)
        assert len(sols) == 1 and sols[0] == exp, f"{name}: expected 1 solution, got {len(sols)}"
        print(f"[PASS] {name}: unique 4x4 Stostone solution verified (2^16 exhaustive)")
