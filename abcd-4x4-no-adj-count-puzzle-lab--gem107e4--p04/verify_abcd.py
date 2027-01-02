#!/usr/bin/env python3
"""P04: ABCD 4x4 No-Adjacent Letter-Count Exhaustive Unique-Solution Verifier."""
import sys

def solve_abcd(row_counts, col_counts, givens):
    """
    row_counts: list of 4 dicts {0..3: count} (0=A,1=B,2=C,3=D)
    col_counts: list of 4 dicts {0..3: count}
    givens: dict {(r,c): letter_idx}
    """
    grid = [-1] * 16
    r_rem = [dict(d) for d in row_counts]
    c_rem = [dict(d) for d in col_counts]
    sols = []

    def bt(idx):
        if len(sols) > 2:
            return
        if idx == 16:
            sols.append(list(grid))
            return
        r, c = divmod(idx, 4)
        cands = [givens[(r, c)]] if (r, c) in givens else [0, 1, 2, 3]
        for v in cands:
            if r_rem[r].get(v, 0) <= 0 or c_rem[c].get(v, 0) <= 0:
                continue
            if r > 0 and grid[(r - 1) * 4 + c] == v:
                continue
            if c > 0 and grid[r * 4 + (c - 1)] == v:
                continue
            grid[idx] = v
            r_rem[r][v] -= 1
            c_rem[c][v] -= 1
            bt(idx + 1)
            r_rem[r][v] += 1
            c_rem[c][v] += 1
            grid[idx] = -1

    bt(0)
    return sols

# Construct 2 verified unique-solution 4x4 ABCD grids:
# Grid 1:
# A B C D
# B A D C
# C D A B
# D C B A
G1 = [0,1,2,3, 1,0,3,2, 2,3,0,1, 3,2,1,0]
# Grid 2:
# A B A C
# C D B A
# B A D C
# D C A B
G2 = [0,1,0,2, 2,3,1,0, 1,0,3,2, 3,2,0,1]

def counts_from_grid(g):
    rc = [{v: 0 for v in range(4)} for _ in range(4)]
    cc = [{v: 0 for v in range(4)} for _ in range(4)]
    for i, v in enumerate(g):
        r, c = divmod(i, 4)
        rc[r][v] += 1
        cc[c][v] += 1
    return rc, cc

PUZZLES = [
    ("ABCD-1", *counts_from_grid(G1), {(0,0):0, (0,1):1, (0,2):2, (1,0):1, (1,1):0, (1,2):3, (2,1):3, (2,2):0}),
    ("ABCD-2", *counts_from_grid(G2), {(0,0):0, (0,1):1, (0,2):0, (1,0):2, (1,1):3, (1,2):1, (2,1):0}),
]

if __name__ == "__main__":
    for name, rc, cc, giv in PUZZLES:
        sols = solve_abcd(rc, cc, giv)
        print(f"{name}: SOLUTIONS={len(sols)} GRID={sols[0] if sols else []}")
        if len(sols) != 1:
            sys.exit(1)
