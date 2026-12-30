#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for 4x4 Nanro levels NR-1 and NR-2."""
from collections import deque

LEVELS = [
    {"id": "NR-1",
     "regions": [[0,0,1,1],[0,0,1,2],[3,3,2,2],[3,3,2,2]],
     "givens": {(0,0):3, (0,2):2, (2,0):3, (2,2):4},
     "expected": [[3,3,2,2],[0,3,0,4],[3,0,4,4],[3,3,4,0]]},
    {"id": "NR-2",
     "regions": [[0,0,0,1],[0,2,1,1],[2,2,3,1],[2,3,3,3]],
     "givens": {(0,0):4, (0,3):3, (1,2):3, (2,0):3, (3,2):2},
     "expected": [[4,4,4,3],[4,0,3,0],[3,3,2,3],[3,0,2,0]]},
]

def solve(lvl):
    regions, givens = lvl["regions"], lvl["givens"]
    reg_cells = {}
    for r in range(4):
        for c in range(4): reg_cells.setdefault(regions[r][c], []).append((r, c))
    sols = []
    for mask in range(1, 1 << 16):
        if any(not (mask & (1 << (r*4 + c))) for (r, c) in givens): continue
        ok = True
        for r in range(3):
            for c in range(3):
                if all(mask & (1 << ((r+dr)*4 + (c+dc))) for dr in (0,1) for dc in (0,1)):
                    ok = False; break
            if not ok: break
        if not ok: continue
        grid = [[0]*4 for _ in range(4)]
        for rid, cells in reg_cells.items():
            cnt = sum(1 for (r, c) in cells if (mask & (1 << (r*4 + c))))
            if cnt == 0: ok = False; break
            for (r, c) in cells:
                if mask & (1 << (r*4 + c)):
                    grid[r][c] = cnt
                    if (r, c) in givens and givens[(r, c)] != cnt: ok = False; break
            if not ok: break
        if not ok: continue
        for r in range(4):
            for c in range(4):
                if grid[r][c] == 0: continue
                for dr, dc in ((0,1),(1,0)):
                    nr, nc = r+dr, c+dc
                    if nr < 4 and nc < 4 and grid[nr][nc] == grid[r][c] and regions[r][c] != regions[nr][nc]:
                        ok = False; break
                if not ok: break
            if not ok: break
        if not ok: continue
        nums = [(r, c) for r in range(4) for c in range(4) if grid[r][c] > 0]
        seen = {nums[0]}; q = deque([nums[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] > 0 and (nr, nc) not in seen:
                    seen.add((nr, nc)); q.append((nr, nc))
        if len(seen) == len(nums):
            sols.append(grid)
    return sols

if __name__ == "__main__":
    for lvl in LEVELS:
        sols = solve(lvl)
        assert len(sols) == 1 and sols[0] == lvl["expected"], f"{lvl['id']} failed: {len(sols)} sols"
        print(f"[PASS] {lvl['id']}: SOLUTIONS=1 (exhaustive 2^16 unique, matches expected)")
