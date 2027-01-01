#!/usr/bin/env python3
"""
P04: Detour 4x4 Exhaustive Unique-Solution Verifier
Rules:
  1. Draw a single closed Hamiltonian loop visiting all 16 cells of the 4x4 grid.
  2. Each region's clue number equals the exact number of 90-degree turns the loop makes inside that region.
"""

def all_hamiltonian_cycles_4x4():
    adj = {}
    for i in range(16):
        r, c = divmod(i, 4)
        adj[i] = [(r+dr)*4+(c+dc) for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0 <= r+dr < 4 and 0 <= c+dc < 4]
    cycles, seen, path, used = [], set(), [0], {0}
    def dfs(u):
        if len(path) == 16:
            if 0 in adj[u]:
                edges = frozenset((min(path[i], path[(i+1)%16]), max(path[i], path[(i+1)%16])) for i in range(16))
                if edges not in seen:
                    seen.add(edges)
                    cycles.append(list(path))
            return
        for v in adj[u]:
            if v not in used:
                used.add(v); path.append(v); dfs(v); path.pop(); used.remove(v)
    dfs(0)
    return cycles

def count_region_turns(cycle, regions):
    turns = {}
    n = len(cycle)
    for i in range(n):
        r0, c0 = divmod(cycle[(i - 1) % n], 4)
        r1, c1 = divmod(cycle[i], 4)
        r2, c2 = divmod(cycle[(i + 1) % n], 4)
        is_turn = (r1 - r0 != r2 - r1) or (c1 - c0 != c2 - c1)
        reg = regions[cycle[i]]
        turns[reg] = turns.get(reg, 0) + (1 if is_turn else 0)
    return turns

ALL_CYCLES = all_hamiltonian_cycles_4x4()
REGIONS = [0,0,0,1, 0,2,2,1, 3,2,2,1, 3,3,3,1]

PUZZLES = [
    ("DT-1", REGIONS, {0: 1, 1: 2, 2: 2, 3: 3}),
    ("DT-2", REGIONS, {0: 1, 1: 4, 2: 2, 3: 1}),
]

if __name__ == "__main__":
    assert len(ALL_CYCLES) == 6
    for name, regs, clues in PUZZLES:
        sols = [c for c in ALL_CYCLES if all(count_region_turns(c, regs).get(r, 0) == w for r, w in clues.items())]
        print(f"{name}: SOLUTIONS={len(sols)} CYCLE={sols[0] if sols else []}")
        assert len(sols) == 1
