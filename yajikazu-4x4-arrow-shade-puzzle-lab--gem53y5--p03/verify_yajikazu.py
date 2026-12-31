#!/usr/bin/env python3
"""Exact exhaustive verifier (2^16 grids) for 4x4 Yajisan-Kazusan puzzles (YK-1, YK-2)."""
from collections import deque

PUZZLES = {
    "YK-1": {
        "clues": {
            (0, 0): ("R", 1), (0, 1): ("D", 0), (0, 3): ("D", 1),
            (1, 0): ("R", 2), (1, 1): ("D", 0), (1, 2): ("D", 1),
            (2, 0): ("D", 1), (2, 2): ("L", 2), (2, 3): ("L", 1),
            (3, 1): ("R", 1), (3, 2): ("U", 2),
        }
    },
    "YK-2": {
        "clues": {
            (0, 0): ("R", 1), (0, 1): ("D", 2), (0, 2): ("D", 0), (0, 3): ("L", 1),
            (1, 0): ("D", 1), (1, 1): ("R", 1), (1, 2): ("D", 0),
            (2, 0): ("R", 1), (2, 1): ("R", 2), (2, 2): ("D", 0), (2, 3): ("L", 1),
            (3, 1): ("R", 1), (3, 2): ("U", 0),
        }
    },
}

def valid_masks():
    out = []
    for mask in range(1 << 16):
        ok = True
        for r in range(4):
            for c in range(4):
                if (mask >> (r*4+c)) & 1:
                    if c < 3 and ((mask >> (r*4+c+1)) & 1): ok = False; break
                    if r < 3 and ((mask >> ((r+1)*4+c)) & 1): ok = False; break
            if not ok: break
        if not ok: continue
        whites = [i for i in range(16) if not ((mask >> i) & 1)]
        if not whites: continue
        q = deque([whites[0]]); seen = {whites[0]}
        while q:
            u = q.popleft(); r, c = divmod(u, 4)
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr*4+nc
                    if v not in seen and not ((mask >> v) & 1):
                        seen.add(v); q.append(v)
        if len(seen) == len(whites):
            out.append(mask)
    return out

def count_dir(mask, r, c, d):
    dr, dc = {"U":(-1,0),"D":(1,0),"L":(0,-1),"R":(0,1)}[d]
    cnt, nr, nc = 0, r+dr, c+dc
    while 0 <= nr < 4 and 0 <= nc < 4:
        if (mask >> (nr*4+nc)) & 1: cnt += 1
        nr += dr; nc += dc
    return cnt

def solve(clues):
    sols = []
    for m in valid_masks():
        ok = True
        for (r, c), (d, num) in clues.items():
            if not ((m >> (r*4+c)) & 1):
                if count_dir(m, r, c, d) != num:
                    ok = False; break
        if ok: sols.append(m)
    return sols

if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve(puz["clues"])
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        m = sols[0]
        shaded = [(i//4, i%4) for i in range(16) if (m >> i) & 1]
        liars = [pos for pos in puz["clues"] if (m >> (pos[0]*4+pos[1])) & 1]
        assert len(liars) >= 1, f"{pid} must have at least 1 lying shaded clue"
        print(f"{pid}: SOLUTIONS={len(sols)} shaded={shaded} lying_clues={liars}")
