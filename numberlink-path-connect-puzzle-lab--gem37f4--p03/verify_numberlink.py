#!/usr/bin/env python3
"""Verify unique full-grid simple-path solutions for both 4x4 Numberlink puzzles."""

PUZZLES = [
    ("Numberlink-1", {1:((0,0),(2,3)), 2:((1,0),(3,3)), 3:((2,0),(2,1))},
     [[1,1,1,1],[2,2,2,1],[3,3,2,1],[3,3,2,2]]),
    ("Numberlink-2", {1:((0,0),(3,0)), 2:((0,1),(2,2)), 3:((1,1),(3,2)), 4:((0,3),(3,3))},
     [[1,2,2,4],[1,3,2,4],[1,3,2,4],[1,3,3,4]]),
]

def solve(endpoints):
    N = 4
    colors = sorted(endpoints.keys())
    grid = [[0]*N for _ in range(N)]
    for col, (a, b) in endpoints.items():
        grid[a[0]][a[1]] = col; grid[b[0]][b[1]] = col
    sols = []
    def dfs(ci, r, c):
        if len(sols) >= 2: return
        col = colors[ci]; target = endpoints[col][1]
        if (r, c) == target:
            if ci + 1 == len(colors):
                if all(grid[rr][cc] != 0 for rr in range(N) for cc in range(N)):
                    sols.append([row[:] for row in grid])
            else:
                nr, nc = endpoints[colors[ci + 1]][0]
                dfs(ci + 1, nr, nc)
            return
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0<=nr<N and 0<=nc<N:
                if (nr, nc) == target:
                    dfs(ci, nr, nc)
                elif grid[nr][nc] == 0:
                    grid[nr][nc] = col
                    dfs(ci, nr, nc)
                    grid[nr][nc] = 0
    sr, sc = endpoints[colors[0]][0]
    dfs(0, sr, sc)
    return sols

if __name__ == "__main__":
    for name, ep, expected in PUZZLES:
        sols = solve(ep)
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"{name}: solution mismatch"
        print(f"[PASS] {name}: unique full-grid solution verified")
