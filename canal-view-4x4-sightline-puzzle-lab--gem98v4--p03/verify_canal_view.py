#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P03 Canal View 4x4 puzzles."""
from collections import deque

PUZZLES = [
    ("CV-1", {(0, 0): 3, (1, 0): 1, (1, 3): 3, (3, 0): 0}),
    ("CV-2", {(0, 1): 3, (0, 3): 1, (1, 3): 3, (3, 0): 2}),
]

def solve(clues):
    sols = []
    clue_set = set(clues.keys())
    for mask in range(1 << 16):
        if any((mask >> (r * 4 + c)) & 1 for r, c in clue_set):
            continue
        if any(all((mask >> ((r + dr) * 4 + (c + dc))) & 1 for dr in (0, 1) for dc in (0, 1)) for r in range(3) for c in range(3)):
            continue
        shaded = [(i // 4, i % 4) for i in range(16) if (mask >> i) & 1]
        if not shaded:
            continue
        sset = set(shaded)
        vis = {shaded[0]}; q = deque([shaded[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if (nr, nc) in sset and (nr, nc) not in vis:
                    vis.add((nr, nc)); q.append((nr, nc))
        if len(vis) != len(shaded):
            continue
        ok = True
        for (r, c), target in clues.items():
            cnt = 0
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                while 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) in sset:
                    cnt += 1; nr += dr; nc += dc
            if cnt != target:
                ok = False; break
        if ok:
            sols.append([r * 4 + c for r, c in shaded])
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve(clues)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} WATER={sols[0]}")
