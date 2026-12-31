#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Heteromino puzzles (partition 12 white cells into 4 trominoes
such that no two orthogonally adjacent trominoes have the same shape & orientation)."""

# All 6 oriented tromino types on a 4x4 grid (row, col offsets):
# I_H, I_V, L_0, L_1, L_2, L_3
SHAPES = {
    "IH": [(0, 0), (0, 1), (0, 2)],
    "IV": [(0, 0), (1, 0), (2, 0)],
    "L0": [(0, 0), (1, 0), (1, 1)],
    "L1": [(0, 0), (0, 1), (1, 0)],
    "L2": [(0, 0), (0, 1), (1, 1)],
    "L3": [(0, 1), (1, 0), (1, 1)],
}


def all_placements(blacks):
    res = []
    for name, offs in SHAPES.items():
        for r in range(4):
            for c in range(4):
                cells = [(r + dr, c + dc) for dr, dc in offs]
                if all(0 <= rr < 4 and 0 <= cc < 4 and (rr * 4 + cc) not in blacks for rr, cc in cells):
                    mask = 0
                    for rr, cc in cells:
                        mask |= 1 << (rr * 4 + cc)
                    res.append((name, mask, frozenset(rr * 4 + cc for rr, cc in cells)))
    return res


def adjacent(c1, c2):
    for a in c1:
        r1, col1 = divmod(a, 4)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r1 + dr, col1 + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and (nr * 4 + nc) in c2:
                return True
    return False


def solve_heteromino(blacks, fixed_types):
    """fixed_types: dict mapping cell_idx -> required shape name."""
    target = ((1 << 16) - 1) ^ sum(1 << b for b in blacks)
    pl = all_placements(blacks)
    by_first = {}
    for item in pl:
        first_bit = (item[1] & -item[1]).bit_length() - 1
        by_first.setdefault(first_bit, []).append(item)

    sols = []

    def dfs(used, chosen):
        if used == target:
            sols.append(tuple(chosen))
            return
        rem = target ^ used
        first = (rem & -rem).bit_length() - 1
        for name, mask, cells in by_first.get(first, []):
            if used & mask:
                continue
            ok = True
            for ci, req in fixed_types.items():
                if ci in cells and name != req:
                    ok = False
                    break
            if not ok:
                continue
            for oname, _, ocells in chosen:
                if oname == name and adjacent(cells, ocells):
                    ok = False
                    break
            if ok:
                chosen.append((name, mask, cells))
                dfs(used | mask, chosen)
                chosen.pop()

    dfs(0, [])
    return sols


PUZZLES = [
    {"name": "HT-1", "blacks": {0, 3, 12, 15}, "fixed": {1: "L1", 4: "L0"}},
    {"name": "HT-2", "blacks": {0, 5, 10, 15}, "fixed": {1: "IH", 4: "IV"}},
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_heteromino(p["blacks"], p["fixed"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        if sols:
            print("  TROMINOES:", [(n, sorted(c)) for n, _, c in sols[0]])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
    print("HETEROMINO VERIFIER PASS")
