#!/usr/bin/env python3
"""Exact backtracking uniqueness verifier for 4x4 Train Tracks puzzles."""

PUZZLES = [
    ("TTK-1", (0, 0), (3, 3), [4, 3, 2, 2], [1, 2, 4, 4]),
    ("TTK-2", (0, 0), (0, 3), [2, 3, 4, 3], [4, 3, 2, 3]),
]

def solve_ttk(start, end, row_counts, col_counts, limit=2):
    sols = []
    visited = {start}
    path = [start]
    total_len = sum(row_counts)
    def bt(curr):
        if len(sols) >= limit:
            return
        if curr == end:
            if len(path) == total_len:
                rc = [0] * 4
                cc = [0] * 4
                for r, c in path:
                    rc[r] += 1
                    cc[c] += 1
                if rc == row_counts and cc == col_counts:
                    sols.append(path[:])
            return
        if len(path) >= total_len:
            return
        r, c = curr
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) not in visited:
                if sum(1 for pr, pc in path if pr == nr) + 1 > row_counts[nr]: continue
                if sum(1 for pr, pc in path if pc == nc) + 1 > col_counts[nc]: continue
                visited.add((nr, nc))
                path.append((nr, nc))
                bt((nr, nc))
                path.pop()
                visited.remove((nr, nc))
    bt(start)
    return sols

if __name__ == "__main__":
    for name, start, end, rc, cc in PUZZLES:
        sols = solve_ttk(start, end, rc, cc)
        print(f"{name}: SOLUTIONS={len(sols)} LEN={len(sols[0]) if sols else 0} PATH={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("P04 TRAIN TRACKS SELF-TEST PASS")
