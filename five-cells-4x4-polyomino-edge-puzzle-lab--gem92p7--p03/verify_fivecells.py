#!/usr/bin/env python3
"""
P03: Five-Cells-Style 4x4 Edge-Count Tetromino Partition Verifier
Partition a 4x4 grid into 4 connected 4-cell polyominoes (regions 0..3).
Each clue cell specifies the exact count (1..3) of its 4 sides that are
either a region border or an outer grid boundary.
"""
from collections import deque

# Enumerate all canonical partitions of 4x4 into four 4-cell connected regions
def all_4x4_tetromino_partitions():
    parts = []
    grid = [-1] * 16

    def grow(reg_id, cells, frontier):
        if len(cells) == 4:
            if reg_id == 3:
                parts.append(tuple(grid))
                return
            nxt = grid.index(-1)
            grid[nxt] = reg_id + 1
            nf = set()
            r, c = divmod(nxt, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr*4+nc] == -1:
                    nf.add(nr*4+nc)
            grow(reg_id + 1, [nxt], nf)
            grid[nxt] = -1
            return
        tried = set()
        for cand in sorted(frontier):
            if cand in tried or grid[cand] != -1:
                continue
            tried.add(cand)
            grid[cand] = reg_id
            nf = set(frontier) - {cand}
            r, c = divmod(cand, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr*4+nc] == -1:
                    nf.add(nr*4+nc)
            grow(reg_id, cells + [cand], nf)
            grid[cand] = -1

    grid[0] = 0
    grow(0, [0], {1, 4})
    # Deduplicate by canonical region relabeling
    uniq = {}
    for p in parts:
        mapping = {}
        canon = []
        for x in p:
            if x not in mapping:
                mapping[x] = len(mapping)
            canon.append(mapping[x])
        uniq[tuple(canon)] = True
    return list(uniq.keys())


def edge_count(part, idx):
    r, c = divmod(idx, 4)
    cnt = 0
    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
        nr, nc = r + dr, c + dc
        if not (0 <= nr < 4 and 0 <= nc < 4) or part[nr*4+nc] != part[idx]:
            cnt += 1
    return cnt


def solve_clues(all_parts, clues):
    sols = []
    for p in all_parts:
        if all(edge_count(p, i) == v for i, v in clues.items()):
            sols.append(p)
    return sols


PUZZLES = {
    "FC-1": {6: 2, 7: 3, 10: 3, 14: 2},
    "FC-2": {6: 2, 7: 3, 13: 2, 14: 2, 15: 2},
}

if __name__ == "__main__":
    all_parts = all_4x4_tetromino_partitions()
    print(f"TOTAL_CANONICAL_4x4_TETROMINO_PARTITIONS={len(all_parts)}")
    for name, clues in PUZZLES.items():
        sols = solve_clues(all_parts, clues)
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
