#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for 4x4 Kuroclone (P03, gem90m5)."""

REG_GRID = [[0, 0, 1, 1], [0, 0, 1, 1], [2, 2, 3, 3], [2, 2, 3, 3]]


def canonical_shape(cells):
    forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = []
                for r, c in cells:
                    x, y = (c, r) if swap else (r, c)
                    pts.append((sx * x, sy * y))
                mr = min(p[0] for p in pts)
                mc = min(p[1] for p in pts)
                forms.append(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return min(forms)


def is_connected(cells):
    if not cells:
        return False
    s = set(cells)
    st = [cells[0]]
    vis = {cells[0]}
    while st:
        r, c = st.pop()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (r + dr, c + dc)
            if nb in s and nb not in vis:
                vis.add(nb)
                st.append(nb)
    return len(vis) == len(s)


def solve_kuroclone(reg_grid, pairs, clues, must_black=()):
    sols = []
    mb = set(must_black)
    clue_pos = {(r, c) for r, c, _ in clues}
    for mask in range(1 << 16):
        black = {(i // 4, i % 4) for i in range(16) if (mask >> i) & 1}
        if not mb.issubset(black):
            continue
        if black & clue_pos:
            continue
        by_reg = {0: [], 1: [], 2: [], 3: []}
        for r, c in black:
            by_reg[reg_grid[r][c]].append((r, c))
        if any(not is_connected(by_reg[rg]) for rg in range(4)):
            continue
        if any(len(by_reg[reg_grid[r][c]]) != k for r, c, k in clues):
            continue
        touch_err = False
        for r, c in black:
            rg = reg_grid[r][c]
            for dr, dc in ((1, 0), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) in black and reg_grid[nr][nc] != rg:
                    touch_err = True
                    break
            if touch_err:
                break
        if touch_err:
            continue
        if any(canonical_shape(by_reg[a]) != canonical_shape(by_reg[b]) for a, b in pairs):
            continue
        sols.append(sorted(r * 4 + c for r, c in black))
    return sols


PUZZLES = [
    {
        "id": "KCL-1",
        "pairs": [(0, 3), (1, 2)],
        "clues": [(1, 1, 2), (0, 2, 1)],
        "must_black": [(0, 0), (3, 3), (2, 0), (0, 3), (2, 3)],
        "expected": [0, 1, 3, 8, 11, 15],
    },
    {
        "id": "KCL-2",
        "pairs": [(0, 1), (2, 3)],
        "clues": [(1, 0, 2), (0, 3, 2), (2, 1, 2), (2, 2, 2)],
        "must_black": [(0, 0), (1, 2), (3, 0), (3, 3)],
        "expected": [0, 1, 6, 7, 8, 12, 14, 15],
    },
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_kuroclone(REG_GRID, p["pairs"], p["clues"], p["must_black"])
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["expected"], f"{p['id']} mismatch: {sols[0]}"
        print(f"{p['id']} PASS: SOLUTIONS=1, black={sols[0]}")
    print("KUROCLONE VERIFIER PASS (2/2 unique puzzles)")
