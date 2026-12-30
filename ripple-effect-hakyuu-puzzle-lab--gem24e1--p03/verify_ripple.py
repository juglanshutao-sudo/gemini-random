#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Ripple Effect (Hakyuu) 5x5 puzzles."""
import sys

PUZZLES = [
    (
        "Puzzle 1",
        [[0,0,0,1,1],[2,2,0,1,1],[2,3,3,4,4],[5,6,6,4,7],[5,6,7,7,7]],
        {(0,3): 2, (1,2): 4},
        [[2,1,3,2,4],[1,2,4,3,1],[3,1,2,1,3],[2,3,1,2,1],[1,2,3,4,2]],
    ),
    (
        "Puzzle 2",
        [[0,0,0,1,1],[2,0,3,4,4],[2,2,3,3,4],[5,5,6,6,4],[5,5,7,6,8]],
        {(0,4): 2, (4,0): 4},
        [[2,3,4,1,2],[3,1,2,4,3],[1,2,1,3,1],[2,1,3,1,2],[4,3,1,2,1]],
    ),
]

def solve(rooms, givens, limit=2):
    room_cells = {}
    for r in range(5):
        for c in range(5):
            room_cells.setdefault(rooms[r][c], []).append((r, c))
    sizes = {k: len(v) for k, v in room_cells.items()}
    grid = [[0]*5 for _ in range(5)]
    for (r, c), v in givens.items():
        grid[r][c] = v
    sols = []

    def valid(r, c, v):
        for rr, cc in room_cells[rooms[r][c]]:
            if (rr != r or cc != c) and grid[rr][cc] == v:
                return False
        for d in range(1, v + 1):
            for nr, nc in ((r-d,c),(r+d,c),(r,c-d),(r,c+d)):
                if 0 <= nr < 5 and 0 <= nc < 5 and grid[nr][nc] == v:
                    return False
        return True

    def bt():
        if len(sols) >= limit:
            return
        best = None
        best_opts = None
        for r in range(5):
            for c in range(5):
                if grid[r][c] == 0:
                    opts = [v for v in range(1, sizes[rooms[r][c]]+1) if valid(r, c, v)]
                    if not opts:
                        return
                    if best is None or len(opts) < len(best_opts):
                        best, best_opts = (r, c), opts
        if best is None:
            sols.append([row[:] for row in grid])
            return
        r, c = best
        for v in best_opts:
            grid[r][c] = v
            bt()
            grid[r][c] = 0

    bt()
    return sols

if __name__ == "__main__":
    for name, rooms, givens, expected in PUZZLES:
        sols = solve(rooms, givens, limit=2)
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"{name}: solution mismatch"
        print(f"[PASS] {name}: SOLUTIONS=1, matches embedded solution")
    sys.exit(0)
