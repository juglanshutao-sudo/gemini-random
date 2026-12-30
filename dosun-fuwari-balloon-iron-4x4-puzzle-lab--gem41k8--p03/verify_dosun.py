#!/usr/bin/env python3
PUZZLES = [
    ("DF-1", [(1, 3), (2, 3)], [[2, 2, 0, 0], [1, 2, 0, -1], [1, 1, 0, -1], [3, 3, 3, 3]]),
    ("DF-2", [(0, 1), (2, 1)], [[3, -1, 0, 0], [3, 3, 0, 1], [2, -1, 1, 1], [2, 2, 2, 1]]),
]

def solve(walls_list, regions):
    walls = set(tuple(x) for x in walls_list)
    reg_cells = {}
    for r in range(4):
        for c in range(4):
            if (r, c) in walls:
                continue
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    rids = sorted(reg_cells.keys())
    grid = [['#' if (r, c) in walls else '.' for c in range(4)] for r in range(4)]
    sols = []
    def bt(idx):
        if idx == len(rids):
            for r in range(4):
                for c in range(4):
                    if grid[r][c] == 'B' and r > 0 and grid[r-1][c] not in ('#', 'B'):
                        return
                    if grid[r][c] == 'I' and r < 3 and grid[r+1][c] not in ('#', 'I'):
                        return
            sols.append([row[:] for row in grid])
            return
        cells = reg_cells[rids[idx]]
        for bi in range(len(cells)):
            for ii in range(len(cells)):
                if bi == ii:
                    continue
                br, bc = cells[bi]
                ir, ic = cells[ii]
                grid[br][bc] = 'B'
                grid[ir][ic] = 'I'
                bt(idx + 1)
                grid[br][bc] = '.'
                grid[ir][ic] = '.'
    bt(0)
    return sols

if __name__ == "__main__":
    for name, w, reg in PUZZLES:
        sols = solve(w, reg)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"[PASS] {name}: unique 4x4 Dosun-Fuwari solution verified")
