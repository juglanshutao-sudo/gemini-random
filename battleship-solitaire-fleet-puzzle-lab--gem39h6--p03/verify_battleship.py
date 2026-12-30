#!/usr/bin/env python3
"""Exact unique-solution verifier for 5x5 Battleship Solitaire (fleet: 1x3, 1x2, 2x1)."""
def solve_bs(row_cnt, col_cnt, fixed_ship=(), fixed_water=()):
    sols, grid, ships = [], [[0]*5 for _ in range(5)], [3, 2, 1, 1]
    def can_place(r, c, sz, horiz):
        cells = [(r, c+k) if horiz else (r+k, c) for k in range(sz)]
        if any(not (0<=rr<5 and 0<=cc<5) for rr, cc in cells): return False
        if any(p in fixed_water for p in cells): return False
        for rr, cc in cells:
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if 0<=rr+dr<5 and 0<=cc+dc<5 and grid[rr+dr][cc+dc]==1: return False
        return True
    def bt(idx, min_sub=0):
        if len(sols) >= 2: return
        if idx == 4:
            if all(sum(grid[r])==row_cnt[r] for r in range(5)) and all(sum(grid[r][c] for r in range(5))==col_cnt[c] for c in range(5)) and all(grid[r][c]==1 for r,c in fixed_ship):
                sols.append([row[:] for row in grid])
            return
        sz = ships[idx]
        for horiz in ([True] if sz==1 else [True, False]):
            for r in range(5):
                for c in range(5):
                    if sz==1 and idx==3 and r*5+c <= min_sub: continue
                    if can_place(r, c, sz, horiz):
                        cells = [(r, c+k) if horiz else (r+k, c) for k in range(sz)]
                        for rr, cc in cells: grid[rr][cc] = 1
                        if all(sum(grid[rr])<=row_cnt[rr] for rr in range(5)) and all(sum(grid[rr][cc] for rr in range(5))<=col_cnt[cc] for cc in range(5)):
                            bt(idx+1, r*5+c if sz==1 else min_sub)
                        for rr, cc in cells: grid[rr][cc] = 0
    bt(0); return sols

PUZZLES = [
    ("Battleship-1", [3,1,2,0,1], [2,2,1,0,2], [(0,1),(4,1)], [(2,2)],
     [[1,1,1,0,0],[0,0,0,0,1],[1,0,0,0,1],[0,0,0,0,0],[0,1,0,0,0]]),
    ("Battleship-2", [2,1,3,0,1], [1,3,0,1,2], [(2,4)], [(0,0)],
     [[0,1,0,0,1],[0,1,0,0,0],[0,1,0,1,1],[0,0,0,0,0],[1,0,0,0,0]]),
]

if __name__ == "__main__":
    for name, rc, cc, fs, fw, exp in PUZZLES:
        sols = solve_bs(rc, cc, fs, fw)
        assert len(sols) == 1 and sols[0] == exp, f"{name}: failed ({len(sols)} sols)"
        print(f"[PASS] {name}: unique 5x5 Battleship Solitaire solution verified")
