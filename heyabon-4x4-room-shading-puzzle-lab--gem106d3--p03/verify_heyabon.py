#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for Heyabon 4x4 Room-Shading Logic Puzzles."""
from collections import deque

PUZZLES = {
    "HB-1": {
        "rooms": [0,0,1,1, 0,2,2,1, 3,2,4,4, 3,3,4,4],
        "clues": {0: 0, 1: 1, 2: 1, 3: 1, 4: 2},
    },
    "HB-2": {
        "rooms": [0,0,0,1, 2,0,1,1, 2,3,3,4, 2,3,4,4],
        "clues": {0: 0, 1: 1, 2: 2, 3: 1, 4: 1},
    },
}

def is_valid(mask, rooms, clues):
    for r in range(4):
        for c in range(4):
            idx = r * 4 + c
            if (mask >> idx) & 1:
                if c + 1 < 4 and ((mask >> (idx + 1)) & 1):
                    return False
                if r + 1 < 4 and ((mask >> (idx + 4)) & 1):
                    return False
    counts = {}
    for i in range(16):
        rm = rooms[i]
        counts[rm] = counts.get(rm, 0) + ((mask >> i) & 1)
    for rm, req in clues.items():
        if counts.get(rm, 0) != req:
            return False
    whites = [i for i in range(16) if not ((mask >> i) & 1)]
    if not whites:
        return False
    seen = {whites[0]}
    q = deque([whites[0]])
    while q:
        u = q.popleft()
        r, c = divmod(u, 4)
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr * 4 + nc
                if not ((mask >> v) & 1) and v not in seen:
                    seen.add(v); q.append(v)
    if len(seen) != len(whites):
        return False
    for r in range(4):
        run_rooms = []
        for c in range(4):
            idx = r * 4 + c
            if (mask >> idx) & 1:
                run_rooms = []
            else:
                if not run_rooms or run_rooms[-1] != rooms[idx]:
                    run_rooms.append(rooms[idx])
                if len(run_rooms) >= 3:
                    return False
    for c in range(4):
        run_rooms = []
        for r in range(4):
            idx = r * 4 + c
            if (mask >> idx) & 1:
                run_rooms = []
            else:
                if not run_rooms or run_rooms[-1] != rooms[idx]:
                    run_rooms.append(rooms[idx])
                if len(run_rooms) >= 3:
                    return False
    return True

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = [[i for i in range(16) if (m >> i) & 1] for m in range(1 << 16) if is_valid(m, pz["rooms"], pz["clues"])]
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"HEYABON {name}: SOLUTIONS=1 BLACK={sols[0]}")
