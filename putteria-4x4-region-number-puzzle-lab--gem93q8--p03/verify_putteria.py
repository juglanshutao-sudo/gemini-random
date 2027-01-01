#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Putteria 4x4 puzzles."""
from collections import defaultdict

PUZZLES = {
    "PT-1": {
        # Regions (sizes: R0=3, R1=2, R2=4, R3=3, R4=4)
        "regions": [
            0, 0, 1, 1,
            0, 2, 2, 3,
            4, 2, 2, 3,
            4, 4, 4, 3,
        ],
        "fixed_placed": [1, 8, 11],  # cell 1 must hold its region size (3)
    },
    "PT-2": {
        # Regions (sizes: R0=4, R1=3, R2=2, R3=4, R4=3)
        "regions": [
            0, 0, 1, 1,
            0, 2, 2, 1,
            0, 3, 3, 4,
            3, 3, 4, 4,
        ],
        "fixed_placed": [0, 3],
    },
}


def solve_putteria(regions, fixed_placed):
    reg_cells = defaultdict(list)
    for idx, r in enumerate(regions):
        reg_cells[r].append(idx)
    reg_size = {r: len(cells) for r, cells in reg_cells.items()}
    reg_ids = sorted(reg_cells.keys())

    sols = []

    def bt(k, placed, used_rows, used_cols):
        if k == len(reg_ids):
            if all(fp in placed for fp in fixed_placed):
                sols.append(sorted(placed))
            return
        r_id = reg_ids[k]
        val = reg_size[r_id]
        for cell in reg_cells[r_id]:
            r, c = divmod(cell, 4)
            # No orthogonal adjacency between placed cells
            adj = False
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr * 4 + nc) in placed:
                    adj = True
                    break
            if adj:
                continue
            # No duplicate value in same row or same column
            if val in used_rows[r] or val in used_cols[c]:
                continue
            placed.add(cell)
            used_rows[r].add(val)
            used_cols[c].add(val)
            bt(k + 1, placed, used_rows, used_cols)
            placed.remove(cell)
            used_rows[r].remove(val)
            used_cols[c].remove(val)

    bt(0, set(), [set() for _ in range(4)], [set() for _ in range(4)])
    return sols


if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = solve_putteria(pz["regions"], pz["fixed_placed"])
        print(f"{name}: SOLUTIONS={len(sols)} PLACED={sols}")
