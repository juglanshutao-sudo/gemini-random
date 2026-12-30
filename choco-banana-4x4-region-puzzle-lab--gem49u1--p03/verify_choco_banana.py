#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Batch 49 P03 Choco Banana 4x4 puzzles."""
PUZZLES = [
    {
        "id": "CB-1",
        "clues": {(3, 3): 3, (1, 3): 10, (0, 3): 2, (1, 1): 1, (2, 3): 10, (3, 2): 3},
        "solution": [[0, 0, 1, 1], [0, 1, 0, 0], [0, 0, 0, 0], [0, 1, 1, 1]],
    },
    {
        "id": "CB-2",
        "clues": {(2, 1): 6, (0, 1): 8, (3, 0): 8, (1, 1): 8, (1, 3): 8, (0, 3): 1},
        "solution": [[1, 0, 0, 1], [0, 0, 0, 0], [0, 1, 1, 1], [0, 1, 1, 1]],
    },
]

def components(g):
    seen = [[False]*4 for _ in range(4)]
    out = []
    for r in range(4):
        for c in range(4):
            if not seen[r][c]:
                col = g[r][c]
                q = [(r, c)]
                seen[r][c] = True
                cells = []
                while q:
                    cr, cc = q.pop()
                    cells.append((cr, cc))
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        nr, nc = cr+dr, cc+dc
                        if 0<=nr<4 and 0<=nc<4 and not seen[nr][nc] and g[nr][nc]==col:
                            seen[nr][nc] = True
                            q.append((nr, nc))
                out.append((col, cells))
    return out

def is_rect(cells):
    rs = [r for r,_ in cells]; cs = [c for _,c in cells]
    return (max(rs)-min(rs)+1)*(max(cs)-min(cs)+1) == len(cells)

for pz in PUZZLES:
    sols = []
    for mask in range(1<<16):
        g = [[(mask>>(r*4+c))&1 for c in range(4)] for r in range(4)]
        comps = components(g)
        ok = True
        sizes = [[0]*4 for _ in range(4)]
        for col, cells in comps:
            rect = is_rect(cells)
            if (col == 1 and not rect) or (col == 0 and rect):
                ok = False; break
            for r, c in cells:
                sizes[r][c] = len(cells)
        if not ok:
            continue
        if all(sizes[r][c] == v for (r,c), v in pz["clues"].items()):
            sols.append(g)
    assert len(sols) == 1, f"{pz['id']}: expected 1 solution, found {len(sols)}"
    assert sols[0] == pz["solution"], f"{pz['id']}: recorded solution mismatch"
    print(f"PASS {pz['id']}: SOLUTIONS=1, black_cells={sum(sum(r) for r in sols[0])}")
