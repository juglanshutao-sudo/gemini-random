#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Cojun puzzles (regions filled 1..k, no ortho equal, upper > lower in same region)."""

def solve_cojun(regions, givens):
    # regions: list of 16 region IDs; givens: dict {cell: val}
    reg_cells = {}
    for idx, rid in enumerate(regions):
        reg_cells.setdefault(rid, []).append(idx)
    reg_size = {rid: len(cs) for rid, cs in reg_cells.items()}
    grid = [0] * 16
    used_in_reg = {rid: set() for rid in reg_cells}
    for idx, val in givens.items():
        grid[idx] = val
        used_in_reg[regions[idx]].add(val)

    order = [i for i in range(16) if i not in givens]
    sols = []

    def valid(idx, val):
        r, c = divmod(idx, 4)
        rid = regions[idx]
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                nb = nr * 4 + nc
                if grid[nb] == val:
                    return False
        # Vertical same-region rule: upper > lower
        if r > 0 and regions[(r - 1) * 4 + c] == rid and grid[(r - 1) * 4 + c] != 0:
            if not (grid[(r - 1) * 4 + c] > val):
                return False
        if r < 3 and regions[(r + 1) * 4 + c] == rid and grid[(r + 1) * 4 + c] != 0:
            if not (val > grid[(r + 1) * 4 + c]):
                return False
        return True

    def bt(pos):
        if len(sols) > 2:
            return
        if pos == len(order):
            sols.append(grid[:])
            return
        idx = order[pos]
        rid = regions[idx]
        for val in range(1, reg_size[rid] + 1):
            if val not in used_in_reg[rid] and valid(idx, val):
                grid[idx] = val
                used_in_reg[rid].add(val)
                bt(pos + 1)
                used_in_reg[rid].remove(val)
                grid[idx] = 0

    bt(0)
    return sols

# Two carefully designed 4x4 Cojun puzzles
PUZZLES = {
    "CJ-1": {"regions": [0, 0, 1, 1, 0, 2, 2, 1, 3, 2, 4, 4, 3, 3, 4, 4], "givens": {2: 1, 8: 2, 10: 2}},
    "CJ-2": {"regions": [0, 0, 0, 1, 2, 2, 0, 1, 2, 3, 3, 1, 4, 4, 3, 3], "givens": {0: 1, 15: 4}},
}

if __name__ == "__main__":
    for name, p in PUZZLES.items():
        sols = solve_cojun(p["regions"], p["givens"])
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1
