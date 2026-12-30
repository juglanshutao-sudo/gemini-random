#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Kuromasu (Kurodoko) 5x5 puzzles."""
import sys

PUZZLES = [
    (
        "Puzzle 1",
        {(0,0):5,(0,3):6,(2,1):3,(2,3):5,(4,3):6},
        [[0,1,0,0,1],[0,0,0,0,0],[0,0,1,0,1],[0,1,0,0,0],[0,0,1,0,0]],
    ),
    (
        "Puzzle 2",
        {(0,0):5,(1,0):2,(2,3):4,(4,0):2,(4,2):7},
        [[0,0,0,0,1],[0,1,0,1,0],[1,0,0,0,0],[0,0,0,1,0],[0,1,0,0,0]],
    ),
]

def solve(clues, limit=2):
    grid = [[-1]*5 for _ in range(5)]
    for (r, c) in clues:
        grid[r][c] = 0
    sols = []
    def connected(g):
        whites = [(r, c) for r in range(5) for c in range(5) if g[r][c] == 0]
        if not whites:
            return False
        seen = {whites[0]}
        st = [whites[0]]
        while st:
            r, c = st.pop()
            for nr, nc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if 0 <= nr < 5 and 0 <= nc < 5 and g[nr][nc] == 0 and (nr, nc) not in seen:
                    seen.add((nr, nc)); st.append((nr, nc))
        return len(seen) == len(whites)
    def ok(g, full=False):
        for (r, c), target in clues.items():
            mn = mx = 1
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                blocked = False
                while 0 <= nr < 5 and 0 <= nc < 5:
                    if g[nr][nc] == 1:
                        break
                    if g[nr][nc] == 0 and not blocked:
                        mn += 1; mx += 1
                    else:
                        blocked = True; mx += 1
                    nr += dr; nc += dc
            if full and mn != target:
                return False
            if not full and (mn > target or mx < target):
                return False
        return True
    cells = [(r, c) for r in range(5) for c in range(5) if (r, c) not in clues]
    def bt(i):
        if len(sols) >= limit:
            return
        if i == len(cells):
            if ok(grid, True) and connected(grid):
                sols.append([row[:] for row in grid])
            return
        r, c = cells[i]
        for v in (0, 1):
            if v == 1 and any(0 <= nr < 5 and 0 <= nc < 5 and grid[nr][nc] == 1 for nr, nc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1))):
                continue
            grid[r][c] = v
            if ok(grid, False):
                bt(i + 1)
            grid[r][c] = -1
    bt(0)
    return sols

if __name__ == "__main__":
    for name, clues, expected in PUZZLES:
        sols = solve(clues, limit=2)
        assert len(sols) == 1, f"{name}: expected 1, got {len(sols)}"
        assert sols[0] == expected, f"{name}: mismatch"
        print(f"[PASS] {name}: SOLUTIONS=1, matches embedded solution")
    sys.exit(0)
