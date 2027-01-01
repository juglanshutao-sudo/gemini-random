#!/usr/bin/env python3
"""P03: Nawabari 4x4 Territory Rectangle Partition Exhaustive Unique-Solution Verifier.
Rule: Partition the 4x4 grid into disjoint rectangles so each rectangle contains
exactly one clue cell, and each clue number equals the number of rectangle-boundary
edges (including outer grid border) touching that clue cell (0..4).
"""


def all_rect_partitions():
    parts = []
    grid = [[-1] * 4 for _ in range(4)]

    def bt(rid):
        r0 = c0 = -1
        for r in range(4):
            for c in range(4):
                if grid[r][c] == -1:
                    r0, c0 = r, c
                    break
            if r0 != -1:
                break
        if r0 == -1:
            parts.append(tuple(tuple(row) for row in grid))
            return
        for r1 in range(r0, 4):
            for c1 in range(c0, 4):
                ok = True
                for r in range(r0, r1 + 1):
                    for c in range(c0, c1 + 1):
                        if grid[r][c] != -1:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                for r in range(r0, r1 + 1):
                    for c in range(c0, c1 + 1):
                        grid[r][c] = rid
                bt(rid + 1)
                for r in range(r0, r1 + 1):
                    for c in range(c0, c1 + 1):
                        grid[r][c] = -1

    bt(0)
    return parts


def border_count(grid, r, c):
    rid = grid[r][c]
    cnt = 0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if not (0 <= nr < 4 and 0 <= nc < 4) or grid[nr][nc] != rid:
            cnt += 1
    return cnt


def solve(clues, parts=None):
    if parts is None:
        parts = all_rect_partitions()
    target_rects = len(clues)
    sols = []
    for p in parts:
        num_rects = max(max(row) for row in p) + 1
        if num_rects != target_rects:
            continue
        seen = set()
        ok = True
        for (r, c), v in clues.items():
            rid = p[r][c]
            if rid in seen or border_count(p, r, c) != v:
                ok = False
                break
            seen.add(rid)
        if ok:
            sols.append(p)
    return sols


PUZZLES = {
    "NW-1": {(0, 2): 2, (1, 0): 2, (2, 0): 3, (2, 1): 3, (2, 2): 3, (3, 2): 3},
    "NW-2": {(0, 0): 3, (0, 3): 4, (1, 0): 2, (1, 2): 3, (2, 3): 2, (3, 0): 3, (3, 2): 4},
}


if __name__ == "__main__":
    parts = all_rect_partitions()
    print(f"Total 4x4 rectangle partitions: {len(parts)}")
    assert len(parts) == 70878
    for name, clues in PUZZLES.items():
        sols = solve(clues, parts)
        print(f"{name}: SOLUTIONS={len(sols)}, sol={sols[0]}")
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
    print("NAWABARI 4x4 EXHAUSTIVE VERIFY PASS")
