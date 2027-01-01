#!/usr/bin/env python3
"""
P03: Bosnian Road 4x4 Exhaustive Unique-Solution Verifier (2^16 = 65,536 states)
Rules:
  1. Shaded cells form a single closed orthogonal loop (every shaded cell has degree 2, connected).
  2. No 2x2 block is completely shaded.
  3. Clue cells are unshaded, and each clue number equals the count of shaded cells among its 8 neighbors.
"""
from collections import deque

def solve_bosnian(clues):
    sols = []
    clue_set = set(clues.keys())
    for mask in range(1, 1 << 16):
        # Clue cells cannot be shaded
        bad = False
        for c in clue_set:
            if (mask >> c) & 1:
                bad = True; break
        if bad:
            continue
        # No 2x2 shaded
        for r in range(3):
            for c in range(3):
                b = (1 << (r*4+c)) | (1 << (r*4+c+1)) | (1 << ((r+1)*4+c)) | (1 << ((r+1)*4+c+1))
                if (mask & b) == b:
                    bad = True; break
            if bad: break
        if bad:
            continue
        # Degree 2 and single connected component
        shaded = [i for i in range(16) if (mask >> i) & 1]
        if len(shaded) < 4:
            continue
        deg_ok = True
        for i in shaded:
            r, c = divmod(i, 4)
            deg = 0
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and ((mask >> (nr*4+nc)) & 1):
                    deg += 1
            if deg != 2:
                deg_ok = False; break
        if not deg_ok:
            continue
        # Connected BFS
        q = deque([shaded[0]])
        vis = {shaded[0]}
        while q:
            u = q.popleft()
            r, c = divmod(u, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr*4+nc
                    if ((mask >> v) & 1) and v not in vis:
                        vis.add(v); q.append(v)
        if len(vis) != len(shaded):
            continue
        # Check 8-neighbor clues
        for idx, want in clues.items():
            r, c = divmod(idx, 4)
            cnt = 0
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0: continue
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < 4 and 0 <= nc < 4 and ((mask >> (nr*4+nc)) & 1):
                        cnt += 1
            if cnt != want:
                bad = True; break
        if not bad:
            sols.append(shaded)
    return sols

PUZZLES = [
    ("BR-1", {5: 6, 15: 3}),
    ("BR-2", {0: 3, 6: 7}),
]

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_bosnian(clues)
        print(f"{name}: SOLUTIONS={len(sols)} SHADED={sols[0] if sols else []}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
