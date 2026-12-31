#!/usr/bin/env python3
"""Exhaustive verifier for P04 Hakoiri 4x4 Tri-Symbol Region puzzles.
Symbols: 0=empty, 1=Circle(O), 2=Triangle(T), 3=Square(S).
Rules:
  1. Each 4-cell region contains exactly one 1, one 2, one 3 (and one empty 0).
  2. No two identical non-zero symbols share an edge or corner (8-neighbors).
  3. All 12 non-zero symbols form a single orthogonally connected component.
"""
from itertools import permutations

def is_connected(grid):
    nz = [i for i, v in enumerate(grid) if v > 0]
    if not nz:
        return True
    seen = {nz[0]}
    stack = [nz[0]]
    while stack:
        u = stack.pop()
        r, c = divmod(u, 4)
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr * 4 + nc
                if grid[v] > 0 and v not in seen:
                    seen.add(v)
                    stack.append(v)
    return len(seen) == len(nz)


def solve_hakoiri(regions, givens):
    # regions: list of 4 lists, each of 4 cell indices
    # givens: dict {cell_idx: sym in 1..3}
    sols = []
    reg_opts = []
    for cells in regions:
        opts = []
        for perm in permutations([0, 1, 2, 3]):
            ok = True
            for idx, val in zip(cells, perm):
                if idx in givens and givens[idx] != val:
                    ok = False; break
            if not ok:
                continue
            # Check internal 8-neighbor conflicts within same region (none possible since 1,2,3 unique!)
            opts.append(perm)
        reg_opts.append(opts)

    grid = [0] * 16

    def ok_so_far(placed_cells):
        for u in placed_cells:
            sv = grid[u]
            if sv == 0:
                continue
            r, c = divmod(u, 4)
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr * 4 + nc
                        if grid[v] == sv:
                            return False
        return True

    def dfs(ri):
        if len(sols) > 2:
            return
        if ri == len(regions):
            if is_connected(grid):
                sols.append(list(grid))
            return
        cells = regions[ri]
        for perm in reg_opts[ri]:
            for idx, val in zip(cells, perm):
                grid[idx] = val
            if ok_so_far(cells):
                dfs(ri + 1)
            for idx in cells:
                grid[idx] = 0

    dfs(0)
    return sols


PUZZLES = {
    "HK-1": {
        "regions": [[0, 1, 4, 5], [2, 3, 6, 7], [8, 9, 12, 13], [10, 11, 14, 15]],
        "givens": {1: 1, 4: 2, 6: 2, 9: 1, 11: 1, 13: 3},
    },
    "HK-2": {
        "regions": [[0, 1, 2, 4], [3, 6, 7, 11], [5, 8, 9, 12], [10, 13, 14, 15]],
        "givens": {0: 1, 3: 1, 14: 3},
    },
}

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = solve_hakoiri(pz["regions"], pz["givens"])
        print(f"{name}: SOLUTIONS={len(sols)} GRID={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected 1, got {len(sols)}"
    print("HAKOIRI 4x4 VERIFIER PASS")
