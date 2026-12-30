#!/usr/bin/env python3
PUZZLES = [
    ("JS-1", [[0, 0, 1, 1], [0, 2, 2, 1], [3, 2, 4, 4], [3, 3, 5, 4]], {0: 3, 1: 2, 2: 2, 3: 2, 4: 3, 5: 1}, {(0, 0): 0, (0, 3): 0, (2, 1): 1, (3, 2): 0}),
    ("JS-2", [[0, 1, 1, 1], [0, 0, 2, 3], [4, 2, 2, 3], [4, 4, 5, 3]], {0: 3, 1: 2, 2: 2, 3: 2, 4: 2, 5: 1}, {(0, 0): 0, (0, 3): 1, (2, 1): 0, (3, 2): 1}),
]

def solve(regions, clues, fixed):
    reg_cells = {}
    for r in range(4):
        for c in range(4):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
        if any(g[r][c] != v for (r, c), v in fixed.items()):
            continue
        if any((g[r][0] == g[r][1] == g[r][2]) or (g[r][1] == g[r][2] == g[r][3]) for r in range(4)):
            continue
        if any((g[0][c] == g[1][c] == g[2][c]) or (g[1][c] == g[2][c] == g[3][c]) for c in range(4)):
            continue
        ok = True
        for rid, clue in clues.items():
            cells = reg_cells[rid]
            v_cnt = sum(g[r][c] for r, c in cells)
            h_cnt = len(cells) - v_cnt
            if v_cnt != clue and h_cnt != clue:
                ok = False
                break
        if ok:
            sols.append(g)
    return sols

if __name__ == "__main__":
    for name, reg, clues, fixed in PUZZLES:
        sols = solve(reg, clues, fixed)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"[PASS] {name}: unique 4x4 Juosan solution verified (2^16 exhaustive)")
