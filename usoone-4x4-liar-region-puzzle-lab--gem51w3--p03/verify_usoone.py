#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Uso-One 4x4 Liar-Region Shading Puzzle."""
PUZZLES = [{"name": "UO-1", "regions": [[0, 0, 1, 1], [0, 0, 1, 1], [2, 2, 3, 3], [2, 2, 3, 3]], "clues": {"0,0": 0, "1,0": 0, "1,1": 2, "0,2": 1, "0,3": 0, "1,2": 0, "1,3": 2, "2,0": 3, "3,1": 2, "2,2": 1, "2,3": 2, "3,2": 1}}, {"name": "UO-2", "regions": [[0, 0, 0, 1], [2, 0, 1, 1], [2, 2, 3, 1], [2, 3, 3, 3]], "clues": {"0,1": 1, "0,2": 3, "1,1": 1, "0,3": 2, "1,3": 1, "2,3": 0, "1,0": 1, "2,0": 1, "2,1": 1, "2,2": 2, "3,1": 1, "3,3": 1}}]

def solve(regions, clues_map):
    clues = {tuple(map(int, k.split(","))): v for k, v in clues_map.items()}
    reg_cells = {}
    for (r, c), v in clues.items():
        reg_cells.setdefault(regions[r][c], []).append((r, c, v))
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(g[r][c] == 1 for (r, c) in clues): continue
        if any(g[r][c] == 1 and ((r+1<4 and g[r+1][c]==1) or (c+1<4 and g[r][c+1]==1)) for r in range(4) for c in range(4)):
            continue
        unsh = [(r, c) for r in range(4) for c in range(4) if g[r][c] == 0]
        seen = {unsh[0]}; st = [unsh[0]]
        while st:
            rr, cc = st.pop()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = rr+dr, cc+dc
                if 0<=nr<4 and 0<=nc<4 and g[nr][nc]==0 and (nr,nc) not in seen:
                    seen.add((nr,nc)); st.append((nr,nc))
        if len(seen) != len(unsh): continue
        ok = True
        for rid, clist in reg_cells.items():
            liars = sum(1 for r, c, val in clist if sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=r+dr<4 and 0<=c+dc<4 and g[r+dr][c+dc]==1) != val)
            if liars != 1:
                ok = False; break
        if ok:
            sols.append(g)
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["regions"], p["clues"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        print(f"PASS {p['name']}: SOLUTIONS=1 shaded={sum(sum(r) for r in sols[0])}")
