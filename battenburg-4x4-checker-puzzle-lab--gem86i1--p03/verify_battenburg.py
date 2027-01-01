#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for P03 Battenburg 4x4."""
PUZZLES = [
    {
        "name": "BT-1",
        "marks": {(0, 0), (0, 1), (2, 1), (2, 2)},
        "row_counts": [3, 1, 3, 1],
        "col_counts": [2, 2, 2, 2],
        "givens": {0: 1},
    },
    {
        "name": "BT-2",
        "marks": {(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)},
        "row_counts": [1, 3, 1, 3],
        "col_counts": [2, 2, 2, 2],
        "givens": {0: 0},
    },
]


def is_checker_2x2(grid, r, c):
    a, b = grid[r * 4 + c], grid[r * 4 + c + 1]
    d, e = grid[(r + 1) * 4 + c], grid[(r + 1) * 4 + c + 1]
    return (a == e) and (b == d) and (a != b)


def solve(puz):
    sols = []
    for mask in range(1 << 16):
        g = [(mask >> i) & 1 for i in range(16)]
        if any(g[k] != v for k, v in puz["givens"].items()):
            continue
        if [sum(g[r * 4:(r + 1) * 4]) for r in range(4)] != puz["row_counts"]:
            continue
        if [sum(g[r * 4 + c] for r in range(4)) for c in range(4)] != puz["col_counts"]:
            continue
        ok = True
        for r in range(3):
            for c in range(3):
                if ((r, c) in puz["marks"]) != is_checker_2x2(g, r, c):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            sols.append([i for i in range(16) if g[i]])
    return sols


if __name__ == "__main__":
    for p in PUZZLES:
        s = solve(p)
        print(f"{p['name']}: SOLUTIONS={len(s)} BLACK={s[0] if s else None}")
        assert len(s) == 1, f"{p['name']} expected 1 solution, got {len(s)}"
