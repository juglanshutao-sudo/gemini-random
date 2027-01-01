#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Compass 4x4 puzzles (Batch 82 P04)."""

PUZZLES = [
    {
        "name": "Four Winds Quadrant",
        "compasses": [
            (0, 1, (0, 2, 0, 3)),
            (1, 3, (2, 1, 0, 1)),
            (2, 1, (2, 2, 1, 1)),
            (3, 2, (1, 0, 1, 0)),
        ],
        "solution": [
            [0, 0, 1, 1],
            [0, 2, 2, 1],
            [0, 2, 3, 1],
            [2, 2, 3, 3],
        ],
    },
    {
        "name": "Crosswind Spiral",
        "compasses": [
            (0, 0, (0, 1, 2, 0)),
            (1, 2, (1, 1, 3, 0)),
            (2, 1, (1, 1, 0, 2)),
            (3, 3, (1, 0, 0, 3)),
        ],
        "solution": [
            [0, 0, 0, 1],
            [0, 2, 1, 1],
            [2, 2, 3, 1],
            [2, 3, 3, 3],
        ],
    },
]


def is_connected(cells) -> bool:
    if not cells:
        return False
    s = set(cells)
    stack = [cells[0]]
    vis = {cells[0]}
    while stack:
        r, c = stack.pop()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (r + dr, c + dc)
            if nb in s and nb not in vis:
                vis.add(nb)
                stack.append(nb)
    return len(vis) == len(s)


def solve_compass(compasses):
    k = len(compasses)
    grid = [[-1] * 4 for _ in range(4)]
    for idx, (cr, cc, _) in enumerate(compasses):
        grid[cr][cc] = idx
    free_cells = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == -1]
    counts = [[0, 0, 0, 0] for _ in range(k)]
    sols = []

    def bt(i):
        if len(sols) > 2:
            return
        if i == len(free_cells):
            for idx, (cr, cc, req) in enumerate(compasses):
                for d in range(4):
                    if req[d] is not None and counts[idx][d] != req[d]:
                        return
            for idx in range(k):
                cells = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == idx]
                if not is_connected(cells):
                    return
            sols.append([row[:] for row in grid])
            return
        r, c = free_cells[i]
        for idx, (cr, cc, req) in enumerate(compasses):
            dn = 1 if r < cr else 0
            ds = 1 if r > cr else 0
            de = 1 if c > cc else 0
            dw = 1 if c < cc else 0
            if ((req[0] is not None and counts[idx][0] + dn > req[0]) or
                (req[1] is not None and counts[idx][1] + ds > req[1]) or
                (req[2] is not None and counts[idx][2] + de > req[2]) or
                (req[3] is not None and counts[idx][3] + dw > req[3])):
                continue
            grid[r][c] = idx
            counts[idx][0] += dn
            counts[idx][1] += ds
            counts[idx][2] += de
            counts[idx][3] += dw
            bt(i + 1)
            counts[idx][0] -= dn
            counts[idx][1] -= ds
            counts[idx][2] -= de
            counts[idx][3] -= dw
            grid[r][c] = -1

    bt(0)
    return sols


def main():
    for idx, p in enumerate(PUZZLES, 1):
        sols = solve_compass(p["compasses"])
        assert len(sols) == 1, f"Puzzle {idx} ({p['name']}) has {len(sols)} solutions"
        assert sols[0] == p["solution"], f"Puzzle {idx} solution mismatch"
        print(f"PASS P04-{idx} ({p['name']}): compasses={len(p['compasses'])}, unique_solutions=1")


if __name__ == "__main__":
    main()
