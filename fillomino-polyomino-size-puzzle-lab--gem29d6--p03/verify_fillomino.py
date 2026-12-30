#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Fillomino 4x4 puzzles (Batch 29 P03)."""

PUZZLES = [
    ({(0, 0): 4, (1, 3): 3, (2, 0): 4, (3, 3): 2, (2, 1): 2, (2, 2): 1, (0, 3): 3}, [[4, 4, 1, 3], [4, 2, 3, 3], [4, 2, 1, 2], [3, 3, 3, 2]]),
    ({(0, 0): 3, (1, 3): 1, (2, 0): 2, (3, 3): 2, (2, 3): 4, (1, 1): 1}, [[3, 3, 2, 2], [3, 1, 4, 1], [2, 4, 4, 4], [2, 1, 2, 2]]),
]

def valid_fillomino(grid):
    vis = [[False]*4 for _ in range(4)]
    for r in range(4):
        for c in range(4):
            if not vis[r][c]:
                v = grid[r][c]
                q = [(r, c)]
                vis[r][c] = True
                cnt = 0
                while q:
                    cr, cc = q.pop()
                    cnt += 1
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        nr, nc = cr+dr, cc+dc
                        if 0 <= nr < 4 and 0 <= nc < 4 and not vis[nr][nc] and grid[nr][nc] == v:
                            vis[nr][nc] = True
                            q.append((nr, nc))
                if cnt != v:
                    return False
    return True

def solve_all(clues):
    grid = [[clues.get((r,c), 0) for c in range(4)] for r in range(4)]
    empties = [(r,c) for r in range(4) for c in range(4) if grid[r][c] == 0]
    sols = []
    def ok_partial(r, c, v):
        q, seen = [(r, c)], {(r, c)}
        while q:
            cr, cc = q.pop()
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                nr, nc = cr+dr, cc+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) not in seen and grid[nr][nc] == v:
                    seen.add((nr, nc))
                    q.append((nr, nc))
                    if len(seen) > v:
                        return False
        return True
    def bt(idx):
        if idx == len(empties):
            if valid_fillomino(grid):
                sols.append([row[:] for row in grid])
            return
        r, c = empties[idx]
        for v in (1, 2, 3, 4):
            grid[r][c] = v
            if ok_partial(r, c, v):
                bt(idx + 1)
        grid[r][c] = 0
    bt(0)
    return sols

for i, (clues, expected) in enumerate(PUZZLES, 1):
    sols = solve_all(clues)
    assert len(sols) == 1, f"Puzzle {i} has {len(sols)} solutions!"
    assert sols[0] == expected, f"Puzzle {i} solution mismatch!"
    print(f"[PASS] Fillomino Puzzle {i} (4x4): SOLUTIONS=1, matches embedded solution.")
