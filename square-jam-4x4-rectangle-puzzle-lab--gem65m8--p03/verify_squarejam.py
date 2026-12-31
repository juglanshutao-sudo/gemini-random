#!/usr/bin/env python3
"""Exhaustive verifier for Square Jam 4x4 puzzles (partition into squares, no 4 corners meeting in '+')."""

def solve_square_jam(clues: dict):
    # clues: {(r, c): side_length}
    # Find all tilings of 4x4 by axis-aligned squares where each clue cell lies in a square of side == clues[(r,c)]
    # and no interior 2x2 vertex has 4 distinct squares meeting (no '+' junction).
    sols = []
    grid = [[-1] * 4 for _ in range(4)]

    def bt(sq_id, squares):
        # Find first empty cell
        pos = None
        for r in range(4):
            for c in range(4):
                if grid[r][c] == -1:
                    pos = (r, c)
                    break
            if pos:
                break
        if pos is None:
            # Check no '+' junction at the 9 interior vertices (vr, vc) in {1,2,3}x{1,2,3}
            for vr in (1, 2, 3):
                for vc in (1, 2, 3):
                    adj = {grid[vr - 1][vc - 1], grid[vr - 1][vc], grid[vr][vc - 1], grid[vr][vc]}
                    if len(adj) == 4:
                        return
            sols.append(tuple(sorted(squares)))
            return
        r0, c0 = pos
        for s in (1, 2, 3, 4):
            if r0 + s > 4 or c0 + s > 4:
                continue
            ok = True
            for r in range(r0, r0 + s):
                for c in range(c0, c0 + s):
                    if grid[r][c] != -1:
                        ok = False; break
                    if (r, c) in clues and clues[(r, c)] != s:
                        ok = False; break
                if not ok:
                    break
            if not ok:
                continue
            for r in range(r0, r0 + s):
                for c in range(c0, c0 + s):
                    grid[r][c] = sq_id
            squares.append((r0, c0, s))
            bt(sq_id + 1, squares)
            squares.pop()
            for r in range(r0, r0 + s):
                for c in range(c0, c0 + s):
                    grid[r][c] = -1

    bt(0, [])
    return sols

PUZZLES = [
    ("SJ-1", {(0, 1): 1, (1, 0): 2, (2, 2): 2}),
    ("SJ-2", {(0, 1): 2, (1, 0): 1, (2, 2): 2}),
]

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_square_jam(clues)
        print(f"{name}: SOLUTIONS={len(sols)} SQUARES={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("SQUARE JAM VERIFIER PASS")
