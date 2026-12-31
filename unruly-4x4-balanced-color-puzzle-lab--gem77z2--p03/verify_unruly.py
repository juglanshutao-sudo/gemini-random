#!/usr/bin/env python3
"""P03: Unruly 4x4 Exhaustive 2^16 Unique-Solution Verifier."""

def is_valid(grid):
    # Each row and col: exactly 2 black (1) and 2 white (0), no 3 consecutive identical
    for r in range(4):
        row = grid[r * 4:(r + 1) * 4]
        if sum(row) != 2:
            return False
        if row[0] == row[1] == row[2] or row[1] == row[2] == row[3]:
            return False
    for c in range(4):
        col = [grid[r * 4 + c] for r in range(4)]
        if sum(col) != 2:
            return False
        if col[0] == col[1] == col[2] or col[1] == col[2] == col[3]:
            return False
    return True

# Puzzles: dict of fixed clues {cell_idx: 0(white) or 1(black)}
PUZZLES = {
    "UN-1": {0: 0, 1: 0, 5: 1, 10: 0, 15: 0, 3: 1, 6: 1},
    "UN-2": {3: 1, 0: 1, 6: 0, 9: 1, 12: 0, 15: 1},
}

def solve(clues):
    sols = []
    for mask in range(1 << 16):
        grid = [(mask >> i) & 1 for i in range(16)]
        if any(grid[k] != v for k, v in clues.items()):
            continue
        if is_valid(grid):
            sols.append(grid)
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve(clues)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={[i for i, v in enumerate(sols[0]) if v == 1]}")
