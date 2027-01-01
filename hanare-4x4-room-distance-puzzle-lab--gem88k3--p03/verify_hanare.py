#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for Hanare 4x4 puzzles."""
from collections import Counter

PUZZLES = [
    {
        "id": "HN-1",
        "rooms": [
            0, 0, 0, 1,
            0, 2, 2, 1,
            3, 2, 4, 1,
            3, 4, 4, 4,
        ],
        "given": [3],
    },
    {
        "id": "HN-2",
        "rooms": [
            0, 0, 1, 1,
            0, 0, 2, 1,
            3, 2, 2, 4,
            3, 3, 4, 4,
        ],
        "given": [2, 12],
    },
]

def check_hanare(rooms, circles_mask):
    sizes = Counter(rooms)
    room_cnt = Counter()
    grid = [[(circles_mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
    for idx in range(16):
        if (circles_mask >> idx) & 1:
            room_cnt[rooms[idx]] += 1
    if any(room_cnt[rid] != 1 for rid in sizes):
        return False
    for r in range(4):
        cols = [c for c in range(4) if grid[r][c]]
        for a, b in zip(cols, cols[1:]):
            gap = b - a - 1
            if gap != abs(sizes[rooms[r * 4 + a]] - sizes[rooms[r * 4 + b]]):
                return False
    for c in range(4):
        rows = [r for r in range(4) if grid[r][c]]
        for a, b in zip(rows, rows[1:]):
            gap = b - a - 1
            if gap != abs(sizes[rooms[a * 4 + c]] - sizes[rooms[b * 4 + c]]):
                return False
    return True

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = []
        for m in range(1 << 16):
            if any(((m >> g) & 1) == 0 for g in pz["given"]):
                continue
            if check_hanare(pz["rooms"], m):
                sols.append([i for i in range(16) if (m >> i) & 1])
        assert len(sols) == 1, f"{pz['id']} not unique: {len(sols)}"
        print(f"{pz['id']}: SOLUTIONS={len(sols)} CIRCLES={sols[0]}")
