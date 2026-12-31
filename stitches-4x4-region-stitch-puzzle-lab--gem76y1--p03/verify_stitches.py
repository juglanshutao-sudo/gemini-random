#!/usr/bin/env python3
"""Exhaustive verifier for P03 Stitches 4x4 puzzles (1 stitch per adjacent region pair, no shared endpoints)."""

def solve_stitches(regions, row_clues, col_clues):
    pair_edges = {}
    for r in range(4):
        for c in range(4):
            a = regions[r][c]
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if nr < 4 and nc < 4:
                    b = regions[nr][nc]
                    if a != b:
                        key = (min(a, b), max(a, b))
                        pair_edges.setdefault(key, []).append(((r, c), (nr, nc)))
    pairs = sorted(pair_edges.keys())
    sols = []

    def dfs(idx, used_cells, chosen):
        if idx == len(pairs):
            rc = [0] * 4; cc = [0] * 4
            for r, c in used_cells:
                rc[r] += 1; cc[c] += 1
            if rc == row_clues and cc == col_clues:
                sols.append(list(chosen))
            return
        for e in pair_edges[pairs[idx]]:
            u, v = e
            if u not in used_cells and v not in used_cells:
                used_cells.add(u); used_cells.add(v); chosen.append(e)
                dfs(idx + 1, used_cells, chosen)
                chosen.pop(); used_cells.remove(v); used_cells.remove(u)

    dfs(0, set(), [])
    return sols

PUZZLES = [
    ("ST-1", [[0,0,0,1],[0,2,2,1],[3,2,1,1],[3,3,3,1]], [3, 4, 3, 2], [2, 4, 4, 2]),
    ("ST-2", [[0,0,1,1],[0,0,2,1],[3,2,2,1],[3,3,3,2]], [2, 3, 4, 1], [2, 4, 3, 1]),
]

if __name__ == "__main__":
    for name, reg, rc, cc in PUZZLES:
        sols = solve_stitches(reg, rc, cc)
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS=1 STITCHES={sols[0]}")
