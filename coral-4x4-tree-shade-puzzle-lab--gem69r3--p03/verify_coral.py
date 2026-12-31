#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for 4x4 Coral puzzles (single tree of shaded cells, no 2x2 shaded, all unshaded touch edge, unordered row/col run lengths)."""
from collections import deque

def run_lengths(bits):
    out, cur = [], 0
    for b in bits:
        if b: cur += 1
        elif cur: out.append(cur); cur = 0
    if cur: out.append(cur)
    return tuple(sorted(out))

def is_valid_coral(mask):
    grid = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
    shaded = [(r, c) for r in range(4) for c in range(4) if grid[r][c]]
    if len(shaded) < 2:
        return False
    # 1. No 2x2 shaded block
    for r in range(3):
        for c in range(3):
            if grid[r][c] and grid[r][c+1] and grid[r+1][c] and grid[r+1][c+1]:
                return False
    # 2. Shaded cells form a tree (connected & edges == nodes - 1)
    q = deque([shaded[0]])
    vis = {shaded[0]}
    edges = 0
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc]:
                edges += 1
                if (nr, nc) not in vis:
                    vis.add((nr, nc)); q.append((nr, nc))
    if len(vis) != len(shaded) or (edges // 2) != len(shaded) - 1:
        return False
    # 3. Every unshaded cell connects to outer boundary via unshaded cells
    q2 = deque()
    vis2 = set()
    for r in range(4):
        for c in range(4):
            if not grid[r][c] and (r in (0, 3) or c in (0, 3)):
                q2.append((r, c)); vis2.add((r, c))
    while q2:
        r, c = q2.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4 and not grid[nr][nc] and (nr, nc) not in vis2:
                vis2.add((nr, nc)); q2.append((nr, nc))
    if len(vis2) != 16 - len(shaded):
        return False
    return True

def clues_of(mask):
    grid = [[(mask >> (r * 4 + c)) & 1 for c in range(4)] for r in range(4)]
    rows = tuple(run_lengths(grid[r]) for r in range(4))
    cols = tuple(run_lengths([grid[r][c] for r in range(4)]) for c in range(4))
    return rows, cols

if __name__ == "__main__":
    by_clue = {}
    for m in range(1 << 16):
        if is_valid_coral(m):
            k = clues_of(m)
            by_clue.setdefault(k, []).append(m)
    uniques = [(k, ms[0]) for k, ms in by_clue.items() if len(ms) == 1 and bin(ms[0]).count("1") in (8, 9)]
    print(f"TOTAL_UNIQUE_CORAL_8_9={len(uniques)}")
    for idx, (k, m) in enumerate(uniques[:2], 1):
        cells = [i for i in range(16) if (m >> i) & 1]
        print(f"CR-{idx}: SOLUTIONS=1 CELLS={cells} ROWS={k[0]} COLS={k[1]}")
