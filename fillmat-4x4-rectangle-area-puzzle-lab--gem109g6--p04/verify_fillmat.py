#!/usr/bin/env python3
"""Exhaustive backtracking verifier for 4x4 Fillmat (Rectangle Area Partition) puzzles."""

PUZZLES = [
    {
        "id": "FM-1",
        "title": "Asymmetric 4x4 Area Partition",
        "clues": {(0, 0): 1, (0, 1): 2, (0, 3): 1, (1, 0): 3, (1, 3): 2, (2, 0): 2, (2, 2): 1, (3, 0): 1, (3, 1): 3},
    },
    {
        "id": "FM-2",
        "title": "Compact 4-Bar Fillmat",
        "clues": {(0, 0): 2, (0, 2): 3, (0, 3): 4, (1, 0): 3, (1, 1): 1, (2, 1): 2, (3, 2): 1},
    },
]


def generate_tilings(n=4):
    """Generate all valid Fillmat partitions of an n x n grid into rectangles of area 1..4
    such that no two orthogonally adjacent rectangles have the same area."""
    grid = [[-1] * n for _ in range(n)]
    rects = []
    results = []

    def backtrack():
        pos = None
        for r in range(n):
            for c in range(n):
                if grid[r][c] == -1:
                    pos = (r, c)
                    break
            if pos:
                break
        if pos is None:
            results.append([row[:] for row in grid])
            return
        r0, c0 = pos
        rid = len(rects)
        for h in range(1, n - r0 + 1):
            for w in range(1, n - c0 + 1):
                area = h * w
                if area > 4:
                    continue
                ok = True
                for r in range(r0, r0 + h):
                    for c in range(c0, c0 + w):
                        if grid[r][c] != -1:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                # Check orthogonal adjacency: no neighbor rectangle may have same area
                adj_conflict = False
                for r in range(r0, r0 + h):
                    for c in range(c0, c0 + w):
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] != -1:
                                nrid = grid[nr][nc]
                                if rects[nrid][4] == area:
                                    adj_conflict = True
                                    break
                        if adj_conflict:
                            break
                    if adj_conflict:
                        break
                if adj_conflict:
                    continue
                for r in range(r0, r0 + h):
                    for c in range(c0, c0 + w):
                        grid[r][c] = rid
                rects.append((r0, c0, h, w, area))
                backtrack()
                rects.pop()
                for r in range(r0, r0 + h):
                    for c in range(c0, c0 + w):
                        grid[r][c] = -1

    backtrack()
    return results


def area_map(tiling):
    counts = {}
    for row in tiling:
        for v in row:
            counts[v] = counts.get(v, 0) + 1
    return [[counts[v] for v in row] for row in tiling]


def verify_all():
    tilings = generate_tilings(4)
    print(f"Total valid 4x4 Fillmat tilings: {len(tilings)}")
    assert len(tilings) == 307, f"Expected 307 tilings, got {len(tilings)}"
    for p in PUZZLES:
        matches = []
        for t in tilings:
            am = area_map(t)
            if all(am[r][c] == val for (r, c), val in p["clues"].items()):
                matches.append((t, am))
        assert len(matches) == 1, f"{p['id']}: expected 1 unique solution, got {len(matches)}"
        t, am = matches[0]
        print(f"PASS {p['id']} ({p['title']}): unique=1 areas={am}")


if __name__ == "__main__":
    verify_all()
