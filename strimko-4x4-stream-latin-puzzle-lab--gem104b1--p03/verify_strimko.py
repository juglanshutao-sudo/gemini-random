#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Strimko 4x4 (Batch 104 P03)."""

PUZZLES = [
    {
        "id": "ST-1",
        "streams": [
            0, 0, 0, 1,
            2, 0, 1, 1,
            2, 2, 3, 1,
            2, 3, 3, 3,
        ],
        "givens": {0: 2, 3: 4, 15: 1},
    },
    {
        "id": "ST-2",
        "streams": [
            0, 1, 1, 1,
            0, 0, 2, 1,
            3, 0, 2, 2,
            3, 3, 3, 2,
        ],
        "givens": {3: 4, 8: 1, 13: 2},
    },
]


def solve(p, limit=2):
    streams = p["streams"]
    grid = [0] * 16
    for idx, val in p["givens"].items():
        grid[idx] = val
    sols = []

    def bt(pos):
        if len(sols) >= limit:
            return
        while pos < 16 and grid[pos] != 0:
            pos += 1
        if pos == 16:
            sols.append(tuple(grid))
            return
        r, c = divmod(pos, 4)
        st = streams[pos]
        used = set()
        for k in range(4):
            used.add(grid[r * 4 + k])
            used.add(grid[k * 4 + c])
        for i in range(16):
            if streams[i] == st:
                used.add(grid[i])
        for v in (1, 2, 3, 4):
            if v not in used:
                grid[pos] = v
                bt(pos + 1)
                grid[pos] = 0

    bt(0)
    return sols


def main():
    for p in PUZZLES:
        sols = solve(p)
        print(f"{p['id']}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1, f"{p['id']} not unique: {len(sols)}"


if __name__ == "__main__":
    main()
