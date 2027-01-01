#!/usr/bin/env python3
"""
P03: Country Road 4x4 Region Loop Puzzle — Exhaustive Unique-Solution Verifier
Batch: 20270101-gem-81d6 (gem81d6)
"""
# 4x4 grid has 12 horizontal edges (r, c)-(r, c+1) and 12 vertical edges (r, c)-(r+1, c) = 24 edges total.
# A simple loop on 4x4 uses a subset of edges where every visited cell has degree 2 and visited cells form 1 cycle.

EDGES = []
for r in range(4):
    for c in range(3):
        EDGES.append(((r, c), (r, c + 1)))
for r in range(3):
    for c in range(4):
        EDGES.append(((r, c), (r + 1, c)))


def enum_all_simple_loops():
    # Backtrack over 16 cells? Faster: enumerate all simple cycles in 4x4 grid graph via canonical start cell.
    adj = {(r, c): [] for r in range(4) for c in range(4)}
    for u, v in EDGES:
        adj[u].append(v)
        adj[v].append(u)
    cells = [(r, c) for r in range(4) for c in range(4)]
    loops = []
    for idx, start in enumerate(cells):
        allowed = set(cells[idx:])
        def dfs(curr, path, visited):
            for nxt in adj[curr]:
                if nxt == start and len(path) >= 4:
                    if path[1] < path[-1]:
                        loops.append(tuple(path))
                elif nxt in allowed and nxt not in visited:
                    visited.add(nxt)
                    path.append(nxt)
                    dfs(nxt, path, visited)
                    path.pop()
                    visited.remove(nxt)
        dfs(start, [start], {start})
    return loops


ALL_LOOPS = enum_all_simple_loops()


def check_country_road(loop, regions, clues):
    """
    regions: 4x4 list of region ids
    clues: dict {region_id: required_visited_count}
    Rules:
      1. Loop visits every region in a single contiguous segment (enters and leaves each region exactly once).
      2. For each region with a clue, number of visited cells in that region equals clue.
      3. No two orthogonally adjacent cells in DIFFERENT regions may both be unvisited.
    """
    visited = set(loop)
    all_regs = {regions[r][c] for r in range(4) for c in range(4)}
    # Check 3: no two adjacent unvisited cells across region border
    for r in range(4):
        for c in range(4):
            if (r, c) in visited:
                continue
            for dr, dc in ((0, 1), (1, 0)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) not in visited:
                    if regions[r][c] != regions[nr][nc]:
                        return False
    # Check 1: count region transitions along cyclic loop; must equal len(all_regs) and visit all regions
    seq = [regions[r][c] for (r, c) in loop]
    visited_regs = set(seq)
    if visited_regs != all_regs:
        return False
    transitions = sum(1 for i in range(len(seq)) if seq[i] != seq[(i + 1) % len(seq)])
    if transitions != len(all_regs):
        return False
    # Check 2: region counts
    counts = {}
    for rg in seq:
        counts[rg] = counts.get(rg, 0) + 1
    for rg, req in clues.items():
        if counts.get(rg, 0) != req:
            return False
    return True


PUZZLES = [
    {
        "id": "CR-1",
        "regions": [
            [0, 0, 1, 1],
            [0, 2, 2, 1],
            [3, 2, 4, 4],
            [3, 3, 4, 4],
        ],
        "clues": {0: 3, 1: 3, 2: 2, 3: 1, 4: 3},
    },
    {
        "id": "CR-2",
        "regions": [
            [0, 0, 0, 1],
            [2, 2, 1, 1],
            [2, 3, 3, 4],
            [3, 3, 4, 4],
        ],
        "clues": {0: 3, 1: 2, 2: 2, 3: 4, 4: 1},
    },
]


def solve(pz):
    return [lp for lp in ALL_LOOPS if check_country_road(lp, pz["regions"], pz["clues"])]


if __name__ == "__main__":
    print(f"Total simple cycles on 4x4 grid: {len(ALL_LOOPS)}")
    for pz in PUZZLES:
        sols = solve(pz)
        print(f"{pz['id']}: SOLUTIONS={len(sols)} LOOP={sols[0] if sols else None}")
