#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for Tetroid 4x4 puzzles (Batch 112, P03)."""

def canon_tetro(cells):
    forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = [(sx * (c if swap else r), sy * (r if swap else c)) for r, c in cells]
                mr, mc = min(p[0] for p in pts), min(p[1] for p in pts)
                forms.append(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return min(forms)

def solve(row_clues, col_clues, fixed_black):
    sols = []
    for mask in range(1 << 16):
        if any(not (mask & (1 << idx)) for idx in fixed_black):
            continue
        if any(sum((mask >> (r * 4 + c)) & 1 for c in range(4)) != row_clues[r] for r in range(4)):
            continue
        if any(sum((mask >> (r * 4 + c)) & 1 for r in range(4)) != col_clues[c] for c in range(4)):
            continue
        if any(all((mask >> ((r + dr) * 4 + (c + dc))) & 1 for dr in (0, 1) for dc in (0, 1)) for r in range(3) for c in range(3)):
            continue
        vis, comps, ok = set(), [], True
        for idx in range(16):
            if ((mask >> idx) & 1) and idx not in vis:
                q, comp = [idx], []
                vis.add(idx)
                while q:
                    cur = q.pop(); r, c = divmod(cur, 4); comp.append((r, c))
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < 4 and 0 <= nc < 4:
                            ni = nr * 4 + nc
                            if ((mask >> ni) & 1) and ni not in vis:
                                vis.add(ni); q.append(ni)
                if len(comp) != 4:
                    ok = False; break
                comps.append((comp, canon_tetro(comp)))
        if not ok or len(comps) < 2:
            continue
        for i in range(len(comps)):
            for j in range(i + 1, len(comps)):
                if comps[i][1] == comps[j][1]:
                    s1 = set(comps[i][0])
                    if any((r + dr, c + dc) in s1 for r, c in comps[j][0] for dr in (-1, 1) for dc in (-1, 1)):
                        ok = False; break
            if not ok: break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

PUZZLES = [
    {"id": "TD-1", "rows": [3,1,2,2], "cols": [2,2,3,1], "fixed": [0, 11]},
    {"id": "TD-2", "rows": [3,1,0,4], "cols": [2,3,2,1], "fixed": [5]},
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["rows"], p["cols"], p["fixed"])
        assert len(sols) == 1, f"{p['id']} expected 1, got {len(sols)}"
        print(f"{p['id']}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
