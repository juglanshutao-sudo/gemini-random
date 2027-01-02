#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for 4x4 Campixu (Nonogram + Region) puzzles."""

PUZZLES = [
    {
        "id": "CP-1",
        "title": "Balanced 5-Region Cross",
        "regions": [
            [0, 0, 1, 1],
            [0, 2, 2, 1],
            [3, 2, 4, 4],
            [3, 3, 4, 4],
        ],
        "expected_shaded": [0, 2, 5, 6, 8, 11, 13, 14],
    },
    {
        "id": "CP-2",
        "title": "Diagonal 5-Region Weave",
        "regions": [
            [0, 0, 1, 1],
            [0, 2, 1, 1],
            [3, 2, 2, 4],
            [3, 3, 4, 4],
        ],
        "expected_shaded": [0, 1, 5, 7, 8, 10, 11, 14],
    },
]


def runs_of(bits):
    res, c = [], 0
    for b in bits:
        if b:
            c += 1
        elif c:
            res.append(c)
            c = 0
    if c:
        res.append(c)
    return tuple(res) if res else (0,)


def solve_campixu(row_clues, col_clues, regions):
    n = 4
    sols = []
    for mask in range(1 << 16):
        grid = [[(mask >> (r * n + c)) & 1 for c in range(n)] for r in range(n)]
        ok = True
        for r in range(n):
            if runs_of(grid[r]) != row_clues[r]:
                ok = False
                break
        if not ok:
            continue
        for c in range(n):
            if runs_of([grid[r][c] for r in range(n)]) != col_clues[c]:
                ok = False
                break
        if not ok:
            continue
        # Campixu region rule: every outlined region must contain at least 1 shaded cell
        # and at least 1 unshaded cell (0 < shaded_count < region_size).
        reg_counts = {}
        reg_sizes = {}
        for r in range(n):
            for c in range(n):
                rid = regions[r][c]
                reg_sizes[rid] = reg_sizes.get(rid, 0) + 1
                reg_counts[rid] = reg_counts.get(rid, 0) + grid[r][c]
        if any(reg_counts[rid] == 0 or reg_counts[rid] == reg_sizes[rid] for rid in reg_sizes):
            continue
        sols.append(mask)
    return sols


def verify_all():
    for p in PUZZLES:
        n = 4
        exp_mask = 0
        for idx in p["expected_shaded"]:
            exp_mask |= 1 << idx
        grid = [[(exp_mask >> (r * n + c)) & 1 for c in range(n)] for r in range(n)]
        row_clues = [runs_of(grid[r]) for r in range(n)]
        col_clues = [runs_of([grid[r][c] for r in range(n)]) for c in range(n)]
        sols = solve_campixu(row_clues, col_clues, p["regions"])
        assert len(sols) == 1, f"{p['id']}: expected 1 unique solution, got {len(sols)}"
        assert sols[0] == exp_mask, f"{p['id']}: unique solution mismatch"
        print(f"PASS {p['id']} ({p['title']}): unique=1 rows={row_clues} cols={col_clues}")


if __name__ == "__main__":
    verify_all()
