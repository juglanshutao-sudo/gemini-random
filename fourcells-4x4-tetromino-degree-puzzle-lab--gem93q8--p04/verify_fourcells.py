#!/usr/bin/env python3
"""Exhaustive partition verifier for Four Cells 4x4 puzzles."""
from collections import deque

# Generate all exact partitions of 4x4 into four 4-cell connected tetrominoes (canonical)
def all_tetromino_partitions():
    parts = []
    # Precompute all connected 4-cell subsets (bitmasks)
    tetros = []
    for mask in range(1 << 16):
        if mask.bit_count() != 4:
            continue
        cells = [i for i in range(16) if (mask >> i) & 1]
        q = deque([cells[0]])
        vis = {cells[0]}
        while q:
            u = q.popleft()
            r, c = divmod(u, 4)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if ((mask >> v) & 1) and v not in vis:
                        vis.add(v); q.append(v)
        if len(vis) == 4:
            tetros.append(mask)

    by_lowbit = {i: [] for i in range(16)}
    for m in tetros:
        lb = (m & -m).bit_length() - 1
        by_lowbit[lb].append(m)

    def bt(used, chosen):
        if used == (1 << 16) - 1:
            parts.append(tuple(chosen))
            return
        rem = ((1 << 16) - 1) ^ used
        lb = (rem & -rem).bit_length() - 1
        for m in by_lowbit[lb]:
            if (m & used) == 0:
                chosen.append(m)
                bt(used | m, chosen)
                chosen.pop()

    bt(0, [])
    return parts


def border_count(part):
    owner = [0] * 16
    for rid, m in enumerate(part):
        for i in range(16):
            if (m >> i) & 1:
                owner[i] = rid
    deg = []
    for i in range(16):
        r, c = divmod(i, 4)
        same = 0
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and owner[nr * 4 + nc] == owner[i]:
                same += 1
        deg.append(4 - same)
    return deg, owner


if __name__ == "__main__":
    parts = all_tetromino_partitions()
    print(f"Total 4x4 tetromino partitions: {len(parts)}")
    # Pick 2 clean puzzles with unique solutions
    for idx, clues in [
        ("FC-1", {5: 2, 6: 2, 7: 3, 8: 3, 9: 2}),
        ("FC-2", {1: 1, 7: 2, 8: 2}),
    ]:
        matches = []
        for p in parts:
            deg, owner = border_count(p)
            if all(deg[k] == v for k, v in clues.items()):
                matches.append(owner)
        print(f"{idx}: SOLUTIONS={len(matches)} SAMPLE={matches[0] if matches else None}")
