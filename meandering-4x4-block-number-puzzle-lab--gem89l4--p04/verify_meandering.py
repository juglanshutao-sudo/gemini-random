#!/usr/bin/env python3
"""Exact backtracking verifier for 4x4 Meandering Numbers puzzles (SOLUTIONS=1)."""

def solve_meandering(regions, givens, limit=2):
    n = len(regions)
    grid = [[givens.get((r, c), 0) for c in range(n)] for r in range(n)]
    reg_cells = {}
    for r in range(n):
        for c in range(n):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    reg_ids = sorted(reg_cells.keys())
    reg_paths = {}
    for k in reg_ids:
        cells = reg_cells[k]
        m = len(cells)
        paths = []
        def build(idx, cur):
            if idx == m:
                paths.append(list(cur))
                return
            val = idx + 1
            for (r, c) in cells:
                if (r, c) in cur: continue
                if grid[r][c] != 0 and grid[r][c] != val: continue
                if idx > 0:
                    pr, pc = cur[-1]
                    if abs(r - pr) + abs(c - pc) != 1: continue
                cur.append((r, c))
                build(idx + 1, cur)
                cur.pop()
        build(0, [])
        reg_paths[k] = paths
    solutions = []
    board = [[0]*n for _ in range(n)]
    def can_place(path):
        for idx, (r, c) in enumerate(path):
            val = idx + 1
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0: continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < n and 0 <= nc < n and board[nr][nc] == val:
                        return False
        return True
    def backtrack(pos):
        if len(solutions) >= limit: return
        if pos == len(reg_ids):
            solutions.append([row[:] for row in board])
            return
        k = reg_ids[pos]
        for path in reg_paths[k]:
            if can_place(path):
                for idx, (r, c) in enumerate(path): board[r][c] = idx + 1
                backtrack(pos + 1)
                for idx, (r, c) in enumerate(path): board[r][c] = 0
    backtrack(0)
    return solutions

PUZZLES = [
    {
        "id": "MN-1",
        "regions": [[0,0,1,1],[0,0,1,1],[2,2,3,3],[2,2,3,3]],
        "givens": {(0,3):2,(0,0):1,(2,3):2,(1,0):4,(3,3):3,(3,1):3},
        "solution": [[1,2,1,2],[4,3,4,3],[1,2,1,2],[4,3,4,3]],
    },
    {
        "id": "MN-2",
        "regions": [[0,0,0,1],[0,0,0,1],[2,2,2,1],[2,2,1,1]],
        "givens": {(3,2):5,(0,1):3,(1,0):1,(0,3):1,(0,2):6},
        "solution": [[2,3,6,1],[1,4,5,2],[5,2,1,3],[4,3,5,4]],
    },
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_meandering(p["regions"], p["givens"], limit=3)
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["solution"], f"{p['id']} solution mismatch"
        print(f"PASS {p['id']}: SOLUTIONS=1")
