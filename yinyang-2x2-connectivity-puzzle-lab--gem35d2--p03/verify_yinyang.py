#!/usr/bin/env python3
import json

LEVELS = [{"name": "Level 1 (4x4)", "clues": [[0, 0, 1], [3, 0, 0], [3, 3, 0], [1, 1, 1], [2, 2, 0]], "solution": [[1, 1, 1, 1], [0, 1, 0, 1], [0, 1, 0, 1], [0, 0, 0, 0]]}, {"name": "Level 2 (4x4)", "clues": [[0, 3, 1], [3, 3, 1], [1, 1, 1], [2, 2, 1]], "solution": [[0, 0, 0, 1], [0, 1, 0, 1], [0, 1, 1, 1], [0, 0, 0, 1]]}]

def is_valid(grid):
    for r in range(3):
        for c in range(3):
            v = grid[r][c]
            if grid[r][c+1] == v and grid[r+1][c] == v and grid[r+1][c+1] == v:
                return False
    for color in (0, 1):
        cells = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == color]
        if not cells:
            return False
        seen = {cells[0]}
        stack = [cells[0]]
        while stack:
            r, c = stack.pop()
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] == color and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    stack.append((nr, nc))
        if len(seen) != len(cells):
            return False
    return True

def main():
    all_valid = []
    for mask in range(1 << 16):
        g = [[(mask >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
        if is_valid(g):
            all_valid.append(g)
    for lv in LEVELS:
        sols = [g for g in all_valid if all(g[r][c] == v for r, c, v in lv["clues"])]
        assert len(sols) == 1, f"{lv['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == lv["solution"], f"{lv['name']} solution mismatch"
        print(f"{lv['name']}: SOLUTIONS=1 VERIFIED ({len(lv['clues'])} clues)")

if __name__ == "__main__":
    main()
