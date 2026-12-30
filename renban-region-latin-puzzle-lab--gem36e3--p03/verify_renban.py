#!/usr/bin/env python3
"""Verify uniqueness and constraint satisfaction for both 4x4 Renban puzzles."""

PUZZLES = [
    {
        "name": "Renban-1",
        "regions": [[0,0,1,1],[0,0,1,1],[2,2,3,3],[2,2,3,3]],
        "givens":  [[1,0,3,0],[0,4,0,0],[2,0,0,0],[0,0,0,1]],
        "sol":     [[1,2,3,4],[3,4,1,2],[2,1,4,3],[4,3,2,1]],
    },
    {
        "name": "Renban-2",
        "regions": [[0,0,1,1],[0,2,2,1],[3,3,2,1],[3,3,2,4]],
        "givens":  [[1,0,0,3],[0,0,1,0],[0,0,0,0],[2,0,0,4]],
        "sol":     [[1,2,4,3],[3,4,1,2],[4,3,2,1],[2,1,3,4]],
    },
]

def solve(regions, givens):
    grid = [r[:] for r in givens]
    reg_cells = {}
    for r in range(4):
        for c in range(4):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    empties = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == 0]
    sols = []
    def ok(r, c, v):
        for k in range(4):
            if k != c and grid[r][k] == v: return False
            if k != r and grid[k][c] == v: return False
        cells = reg_cells[regions[r][c]]
        vals = [grid[rr][cc] for rr, cc in cells if grid[rr][cc] != 0]
        if len(vals) != len(set(vals)): return False
        if len(vals) == len(cells):
            return max(vals) - min(vals) == len(vals) - 1
        return max(vals) - min(vals) < len(cells)
    def bt(i):
        if len(sols) >= 2: return
        if i == len(empties):
            sols.append([r[:] for r in grid]); return
        r, c = empties[i]
        for v in range(1, 5):
            grid[r][c] = v
            if ok(r, c, v): bt(i + 1)
            grid[r][c] = 0
    bt(0)
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["regions"], p["givens"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["sol"], f"{p['name']} solution mismatch"
        print(f"[PASS] {p['name']}: unique solution verified")
