#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Numbrix puzzles (exact unique Hamiltonian path check)."""

PUZZLES = {
    "NB-1": [
        [1, 0, 0, 16],
        [4, 0, 14, 0],
        [0, 0, 9, 12],
        [0, 7, 0, 0],
    ],
    "NB-2": [
        [1, 0, 0, 4],
        [0, 13, 0, 0],
        [0, 16, 0, 0],
        [10, 0, 0, 7],
    ],
}

def solve_all(board):
    clues = {}
    for r in range(4):
        for c in range(4):
            if board[r][c] > 0:
                clues[board[r][c]] = (r, c)
    start = clues[1]
    grid = [[0] * 4 for _ in range(4)]
    grid[start[0]][start[1]] = 1
    sols = []

    def bt(val, r, c):
        if val == 16:
            sols.append([row[:] for row in grid])
            return
        nxt = val + 1
        target = clues.get(nxt)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] == 0:
                if target is not None and (nr, nc) != target:
                    continue
                if target is None and board[nr][nc] > 0:
                    continue
                grid[nr][nc] = nxt
                bt(nxt, nr, nc)
                grid[nr][nc] = 0

    bt(1, start[0], start[1])
    return sols

if __name__ == "__main__":
    for name, b in PUZZLES.items():
        sols = solve_all(b)
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
