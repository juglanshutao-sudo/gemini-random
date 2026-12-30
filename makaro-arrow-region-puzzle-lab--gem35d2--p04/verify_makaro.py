#!/usr/bin/env python3
from collections import defaultdict

LEVELS = [{"name": "Level 1 (4x4)", "regions": [[0, 0, 1, 1], [0, -1, 1, 2], [3, 3, -1, 2], [3, 4, 4, 2]], "arrows": [[1, 1, "U"], [2, 2, "R"]], "givens": [[0, 0, 1]], "solution": [[1, 3, 2, 3], [2, 0, 1, 2], [1, 2, 0, 3], [3, 1, 2, 1]]}, {"name": "Level 2 (4x4)", "regions": [[0, 0, 0, 1], [2, -1, 1, 1], [2, 3, 3, -1], [2, 3, 4, 4]], "arrows": [[1, 1, "D"], [2, 3, "L"]], "givens": [], "solution": [[3, 1, 2, 3], [1, 0, 1, 2], [3, 2, 3, 0], [2, 1, 2, 1]]}]

def solve_makaro(lv):
    regions = lv["regions"]
    arrows = {(r, c): d for r, c, d in lv["arrows"]}
    givens = {(r, c): v for r, c, v in lv["givens"]}
    reg_cells = defaultdict(list)
    white = []
    for r in range(4):
        for c in range(4):
            if regions[r][c] >= 0:
                reg_cells[regions[r][c]].append((r, c))
                white.append((r, c))
    reg_size = {rid: len(cells) for rid, cells in reg_cells.items()}
    grid = [[0]*4 for _ in range(4)]
    for (r, c), v in givens.items():
        grid[r][c] = v
    dir_map = {'U': (-1,0), 'D': (1,0), 'L': (0,-1), 'R': (0,1)}
    sols = []

    def check_arrows():
        for (r, c), d in arrows.items():
            dr, dc = dir_map[d]
            tr, tc = r+dr, c+dc
            if not (0 <= tr < 4 and 0 <= tc < 4 and regions[tr][tc] >= 0):
                return False
            tval = grid[tr][tc]
            for odr, odc in ((1,0),(-1,0),(0,1),(0,-1)):
                nr, nc = r+odr, c+odc
                if (nr, nc) != (tr, tc) and 0 <= nr < 4 and 0 <= nc < 4 and regions[nr][nc] >= 0:
                    if grid[nr][nc] >= tval:
                        return False
        return True

    def bt(idx):
        if len(sols) > 1:
            return
        if idx == len(white):
            if check_arrows():
                sols.append([row[:] for row in grid])
            return
        r, c = white[idx]
        if (r, c) in givens:
            v = givens[(r, c)]
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] == v:
                    return
            for rr, cc in reg_cells[regions[r][c]]:
                if (rr, cc) != (r, c) and grid[rr][cc] == v:
                    return
            bt(idx+1)
            return
        rid = regions[r][c]
        used = {grid[rr][cc] for rr, cc in reg_cells[rid] if grid[rr][cc] > 0}
        for v in range(1, reg_size[rid]+1):
            if v in used:
                continue
            if any(0 <= r+dr < 4 and 0 <= c+dc < 4 and grid[r+dr][c+dc] == v for dr, dc in ((1,0),(-1,0),(0,1),(0,-1))):
                continue
            grid[r][c] = v
            bt(idx+1)
            grid[r][c] = 0

    bt(0)
    return sols

def main():
    for lv in LEVELS:
        sols = solve_makaro(lv)
        assert len(sols) == 1, f"{lv['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == lv["solution"], f"{lv['name']} solution mismatch"
        print(f"{lv['name']}: SOLUTIONS=1 VERIFIED ({len(lv['givens'])} givens)")

if __name__ == "__main__":
    main()
