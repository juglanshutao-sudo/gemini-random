#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Hebichigo 4x4 non-touching snake-strip puzzles."""

PUZZLES = [
    {"id": "HB-1", "clues": {6: 3, 9: 1, 10: 0, 11: 1, 13: 0}},
    {"id": "HB-2", "clues": {5: 3, 8: 1, 11: 1, 12: 0, 13: 0}},
]


def check_snakes(mask):
    shaded = {i for i in range(16) if (mask >> i) & 1}
    if len(shaded) < 6:
        return False
    seen, comps = set(), []
    for s in shaded:
        if s in seen:
            continue
        q, comp = [s], []
        seen.add(s)
        while q:
            u = q.pop(); comp.append(u)
            r, c = divmod(u, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if v in shaded and v not in seen:
                        seen.add(v); q.append(v)
        comps.append(comp)
    if len(comps) != 2:
        return False
    for comp in comps:
        if len(comp) < 3:
            return False
        cset = set(comp)
        endpoints = 0
        for u in comp:
            r, c = divmod(u, 4)
            deg = sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=r+dr<4 and 0<=c+dc<4 and (r+dr)*4+c+dc in cset)
            if deg == 1:
                endpoints += 1
            elif deg != 2:
                return False
        if endpoints != 2:
            return False
    return True


def solve(clues):
    sols = []
    for mask in range(1 << 16):
        ok = True
        for idx, target in clues.items():
            if (mask >> idx) & 1:
                ok = False; break
            r, c = divmod(idx, 4)
            cnt = sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=r+dr<4 and 0<=c+dc<4 and ((mask >> ((r+dr)*4+c+dc)) & 1))
            if cnt != target:
                ok = False; break
        if ok and check_snakes(mask):
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols


if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["clues"])
        assert len(sols) == 1, f"{p['id']} expected 1, got {len(sols)}"
        print(f"{p['id']}: SOLUTIONS={len(sols)} SNAKES={sols[0]}")
