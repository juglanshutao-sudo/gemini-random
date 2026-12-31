#!/usr/bin/env python3
"""
P04: Nuri-Maze 4x4 Exhaustive 2^16 Unique-Solution Verifier
Rules (Nikoli Nuri-Maze):
- Shade cells black so all unshaded (white) cells form a single orthogonally connected tree (no 2x2 all-white or all-black blocks, and no cycles in white cells).
- S (Start), G (Goal), O (Must be on unique S->G path), X (Must NOT be on S->G path) are all unshaded white cells.
"""
from collections import deque

NBRS = [[] for _ in range(16)]
for r in range(4):
    for c in range(4):
        u = r * 4 + c
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                NBRS[u].append(nr * 4 + nc)


def check_nurimaze(black_mask: int, s_idx: int, g_idx: int, o_set: set, x_set: set) -> bool:
    must_white = {s_idx, g_idx} | o_set | x_set
    for u in must_white:
        if (black_mask >> u) & 1:
            return False
    for r in range(3):
        for c in range(3):
            b = sum((black_mask >> ((r + dr) * 4 + (c + dc))) & 1 for dr in (0, 1) for dc in (0, 1))
            if b == 0 or b == 4:
                return False
    whites = [u for u in range(16) if not ((black_mask >> u) & 1)]
    seen = {s_idx}
    parent = {s_idx: -1}
    q = deque([s_idx])
    white_edges = 0
    while q:
        u = q.popleft()
        for v in NBRS[u]:
            if not ((black_mask >> v) & 1):
                white_edges += 1
                if v not in seen:
                    seen.add(v)
                    parent[v] = u
                    q.append(v)
    if len(seen) != len(whites):
        return False
    # Tree check (unique simple path between any two white cells)
    if white_edges // 2 != len(whites) - 1:
        return False
    path = set()
    cur = g_idx
    while cur != -1:
        path.add(cur)
        cur = parent[cur]
    if not o_set.issubset(path):
        return False
    if x_set & path:
        return False
    return True


PUZZLES = {
    "NM-1": {"s": 0, "g": 12, "o": {1, 2, 10}, "x": {5, 8}},
    "NM-2": {"s": 3, "g": 12, "o": {5, 7}, "x": {0, 10, 13}},
}

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = [m for m in range(1 << 16) if check_nurimaze(m, pz["s"], pz["g"], pz["o"], pz["x"])]
        blacks = [i for i in range(16) if sols and (sols[0] >> i) & 1]
        print(f"{name}: SOLUTIONS={len(sols)} BLACKS={blacks}")
        assert len(sols) == 1, f"{name} must have unique solution"
    print("NURI-MAZE VERIFIER PASS")
