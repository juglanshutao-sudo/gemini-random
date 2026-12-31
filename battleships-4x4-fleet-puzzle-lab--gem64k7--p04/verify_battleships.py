#!/usr/bin/env python3
"""Exact backtracking verifier for 4x4 Battleships fleet [3, 2, 1] puzzles."""

N = 4
FLEET = [3, 2, 1]

BOARDS = {
    "BS-1": {
        "row_counts": [3, 1, 2, 0],
        "col_counts": [3, 0, 2, 1],
        "expected": [0, 2, 3, 4, 8, 10],
    },
    "BS-2": {
        "row_counts": [3, 1, 2, 0],
        "col_counts": [3, 0, 1, 2],
        "expected": [0, 2, 3, 4, 8, 11],
    },
}


def ship_placements(length):
    placements = []
    if length == 1:
        for r in range(N):
            for c in range(N):
                placements.append(((r, c),))
        return placements
    for r in range(N):
        for c in range(N - length + 1):
            placements.append(tuple((r, c + k) for k in range(length)))
    for r in range(N - length + 1):
        for c in range(N):
            placements.append(tuple((r + k, c) for k in range(length)))
    return placements


def touches(cells_a, cells_b):
    for r1, c1 in cells_a:
        for r2, c2 in cells_b:
            if abs(r1 - r2) <= 1 and abs(c1 - c2) <= 1:
                return True
    return False


def solve_board(row_counts, col_counts):
    all_opts = [ship_placements(L) for L in FLEET]
    solutions = []

    def bt(idx, placed_cells, r_rem, c_rem):
        if idx == len(FLEET):
            if all(x == 0 for x in r_rem) and all(x == 0 for x in c_rem):
                solutions.append(sorted(r * N + c for r, c in placed_cells))
            return
        for ship in all_opts[idx]:
            if touches(ship, placed_cells):
                continue
            r_next = list(r_rem)
            c_next = list(c_rem)
            ok = True
            for r, c in ship:
                r_next[r] -= 1
                c_next[c] -= 1
                if r_next[r] < 0 or c_next[c] < 0:
                    ok = False
                    break
            if ok:
                bt(idx + 1, placed_cells + list(ship), r_next, c_next)

    bt(0, [], row_counts, col_counts)
    return solutions


def main():
    for name, spec in BOARDS.items():
        sols = solve_board(spec["row_counts"], spec["col_counts"])
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert sols[0] == spec["expected"], f"{name}: mismatch {sols[0]} != {spec['expected']}"
        print(f"{name}: SOLUTIONS=1, cells={sols[0]} PASS")


if __name__ == "__main__":
    main()
