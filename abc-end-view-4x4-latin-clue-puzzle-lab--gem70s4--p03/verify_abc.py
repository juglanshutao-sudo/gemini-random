#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for ABC End View 4x4 (letters A, B, C + 1 blank per row/col)."""
from itertools import permutations

ROW_PERMS = list(permutations(["A", "B", "C", "."]))

def first_seen(seq):
    for ch in seq:
        if ch != ".":
            return ch
    return "."

def solve(clues):
    # clues: dict with top, bottom, left, right (each len 4, "" for no clue)
    sols = []
    for r0 in ROW_PERMS:
        if clues["left"][0] and first_seen(r0) != clues["left"][0]: continue
        if clues["right"][0] and first_seen(reversed(r0)) != clues["right"][0]: continue
        for r1 in ROW_PERMS:
            if clues["left"][1] and first_seen(r1) != clues["left"][1]: continue
            if clues["right"][1] and first_seen(reversed(r1)) != clues["right"][1]: continue
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in ROW_PERMS:
                if clues["left"][2] and first_seen(r2) != clues["left"][2]: continue
                if clues["right"][2] and first_seen(reversed(r2)) != clues["right"][2]: continue
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(({"A", "B", "C", "."} - {r0[c], r1[c], r2[c]}).pop() for c in range(4))
                if clues["left"][3] and first_seen(r3) != clues["left"][3]: continue
                if clues["right"][3] and first_seen(reversed(r3)) != clues["right"][3]: continue
                grid = (r0, r1, r2, r3)
                ok = True
                for c in range(4):
                    col = [grid[r][c] for r in range(4)]
                    if clues["top"][c] and first_seen(col) != clues["top"][c]: ok = False; break
                    if clues["bottom"][c] and first_seen(reversed(col)) != clues["bottom"][c]: ok = False; break
                if ok:
                    sols.append(["".join(row) for row in grid])
    return sols

PUZZLES = {
    'ABC-1': {'top': ['A', 'C', 'B', 'C'], 'bottom': ['', '', '', 'A'], 'left': ['A', 'B', 'A', 'C'], 'right': ['', 'A', '', '']},
    'ABC-2': {'top': ['C', 'A', 'B', 'C'], 'bottom': ['', '', '', ''], 'left': ['C', 'A', 'B', 'C'], 'right': ['', '', '', '']},
}

if __name__ == "__main__":
    for name, cl in PUZZLES.items():
        sols = solve(cl)
        print(f"{name}: SOLUTIONS={len(sols)} GRID={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
