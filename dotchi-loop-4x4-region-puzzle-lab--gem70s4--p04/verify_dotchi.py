#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Dotchi-Loop 4x4 (all simple loops on 4x4 cell grid)."""

def all_simple_cycles_4x4():
    adj = {}
    for r in range(4):
        for c in range(4):
            u = r * 4 + c
            adj[u] = [nr * 4 + nc for nr, nc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0 <= nr < 4 and 0 <= nc < 4]
    cycles = []
    for start in range(16):
        stack = [(start, [start], 1 << start)]
        while stack:
            u, path, mask = stack.pop()
            for v in adj[u]:
                if v == start and len(path) >= 4:
                    if path[1] < path[-1]:
                        cycles.append(tuple(path))
                elif v > start and not (mask & (1 << v)):
                    stack.append((v, path + [v], mask | (1 << v)))
    return cycles

def is_straight(prev_u, u, next_u):
    r0, c0 = divmod(prev_u, 4)
    r2, c2 = divmod(next_u, 4)
    return r0 == r2 or c0 == c2

def check_cycle(cycle, whites, blacks, regions):
    cset = set(cycle)
    if any(b in cset for b in blacks):
        return False
    if not whites.issubset(cset):
        return False
    n = len(cycle)
    mode = {}
    for i, u in enumerate(cycle):
        if u in whites:
            st = is_straight(cycle[(i - 1) % n], u, cycle[(i + 1) % n])
            reg = regions[u]
            if reg in mode and mode[reg] != st:
                return False
            mode[reg] = st
    return True

ALL_CYCLES = all_simple_cycles_4x4()

PUZZLES = {
    "DL-1": {
        "regions": [0,0,1,1, 0,0,1,1, 2,2,3,3, 2,2,3,3],
        "whites": {0, 1, 6, 7, 8, 11, 13, 14},
        "blacks": {2, 3},
    },
    "DL-2": {
        "regions": [0,0,0,1, 0,2,1,1, 2,2,3,1, 2,3,3,3],
        "whites": {1, 4, 5, 8, 10, 11, 13},
        "blacks": {0, 7, 12},
    },
}

if __name__ == "__main__":
    print(f"Total simple cycles on 4x4 grid: {len(ALL_CYCLES)}")
    for name, pz in PUZZLES.items():
        sols = [c for c in ALL_CYCLES if check_cycle(c, pz["whites"], pz["blacks"], pz["regions"])]
        print(f"{name}: SOLUTIONS={len(sols)} CYCLE={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} must have unique solution, got {len(sols)}"
