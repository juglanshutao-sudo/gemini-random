#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P04 Bimaru (Battleship Solitaire) 4x4 puzzles.
Fleet: [3, 2, 1] (total 6 ship cells). No two ships touch orthogonally or diagonally.
"""

def extract_fleet(grid):
    vis = [[False]*4 for _ in range(4)]
    ships = []
    for r in range(4):
        for c in range(4):
            if grid[r][c] and not vis[r][c]:
                comp, stack = [], [(r, c)]
                vis[r][c] = True
                while stack:
                    cr, cc = stack.pop()
                    comp.append((cr, cc))
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0: continue
                            nr, nc = cr + dr, cc + dc
                            if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] and not vis[nr][nc]:
                                vis[nr][nc] = True
                                stack.append((nr, nc))
                rs, cs = {x for x, _ in comp}, {y for _, y in comp}
                if len(rs) > 1 and len(cs) > 1: return None
                if len(rs) == 1:
                    cols = sorted(y for _, y in comp)
                    if cols[-1] - cols[0] + 1 != len(comp): return None
                else:
                    rows = sorted(x for x, _ in comp)
                    if rows[-1] - rows[0] + 1 != len(comp): return None
                ships.append(len(comp))
    return sorted(ships, reverse=True)

def solve_bimaru(row_counts, col_counts, clues):
    sols = []
    for mask in range(1 << 16):
        if mask.bit_count() != 6: continue
        grid = [[(mask >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(grid[r][c] != v for (r, c), v in clues.items()): continue
        if [sum(grid[r]) for r in range(4)] != row_counts: continue
        if [sum(grid[r][c] for r in range(4)) for c in range(4)] != col_counts: continue
        if extract_fleet(grid) == [3, 2, 1]:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

PUZZLES = [
    {"name": "BM-1", "rows": [3, 1, 2, 0], "cols": [3, 0, 2, 1], "clues": {(0, 0): 1}},
    {"name": "BM-2", "rows": [3, 0, 3, 0], "cols": [2, 2, 1, 1], "clues": {(0, 3): 1}},
]

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = solve_bimaru(pz["rows"], pz["cols"], pz["clues"])
        assert len(sols) == 1, f"{pz['name']} not unique: {len(sols)}"
        print(f"{pz['name']}: SOLUTIONS={len(sols)} SHIPS={sols[0]}")
