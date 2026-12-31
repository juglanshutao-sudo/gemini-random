#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P04 Akichi 4x4 puzzles."""

PUZZLES = [
    {"name": "AK-1", "regions": [0, 0, 0, 1, 0, 2, 1, 1, 2, 2, 3, 1, 2, 3, 3, 3], "clues": {0: 1, 1: 3, 2: 1, 3: 4}},
    {"name": "AK-2", "regions": [0, 0, 1, 1, 0, 2, 2, 1, 0, 2, 3, 1, 3, 3, 3, 3], "clues": {0: 1, 1: 2, 2: 2, 3: 2}},
]

def solve(regions, clues):
    reg_cells = {}
    for i, rid in enumerate(regions):
        reg_cells.setdefault(rid, []).append(i)
    sols = []
    for mask in range(1 << 16):
        bad = False
        for r in range(4):
            for c in range(4):
                u = r * 4 + c
                if (mask >> u) & 1:
                    if c + 1 < 4 and ((mask >> (u + 1)) & 1): bad = True; break
                    if r + 1 < 4 and ((mask >> (u + 4)) & 1): bad = True; break
            if bad: break
        if bad: continue
        whites = [i for i in range(16) if not ((mask >> i) & 1)]
        if not whites: continue
        seen = {whites[0]}
        stack = [whites[0]]
        while stack:
            u = stack.pop(); r, c = divmod(u, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr*4+nc
                    if v not in seen and not ((mask >> v) & 1):
                        seen.add(v); stack.append(v)
        if len(seen) != len(whites): continue
        ok = True
        for rid, req in clues.items():
            rc_w = {i for i in reg_cells[rid] if not ((mask >> i) & 1)}
            vis, mx = set(), 0
            for start in rc_w:
                if start in vis: continue
                comp, st = 0, [start]; vis.add(start)
                while st:
                    u = st.pop(); comp += 1; r, c = divmod(u, 4)
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        nr, nc = r+dr, c+dc
                        if 0 <= nr < 4 and 0 <= nc < 4:
                            v = nr*4+nc
                            if v in rc_w and v not in vis:
                                vis.add(v); st.append(v)
                mx = max(mx, comp)
            if mx != req: ok = False; break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        s = solve(p["regions"], p["clues"])
        assert len(s) == 1, f"{p['name']} expected 1, got {len(s)}"
        print(f"{p['name']}: SOLUTIONS=1 BLACK={s[0]}")
