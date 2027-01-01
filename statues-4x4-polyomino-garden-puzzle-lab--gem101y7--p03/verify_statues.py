#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Statues 4x4 puzzles."""
from collections import deque

def canonical_shape(cells):
    forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = [(c * sx, r * sy) if swap else (r * sx, c * sy) for r, c in cells]
                mr = min(p[0] for p in pts); mc = min(p[1] for p in pts)
                forms.append(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return min(forms)

def solve_statues(bank_shapes, black_clues, white_clues):
    target_bank = sorted(bank_shapes)
    sols = []
    for mask in range(1 << 16):
        if any(not ((mask >> b) & 1) for b in black_clues): continue
        if any(((mask >> w) & 1) for w in white_clues): continue
        whites = [i for i in range(16) if not ((mask >> i) & 1)]
        if not whites: continue
        vis = {whites[0]}; q = deque([whites[0]])
        while q:
            u = q.popleft(); ur, uc = divmod(u, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = ur + dr, uc + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if v not in vis and not ((mask >> v) & 1):
                        vis.add(v); q.append(v)
        if len(vis) != len(whites): continue
        blacks = [i for i in range(16) if (mask >> i) & 1]
        bvis = set(); shapes = []
        for b in blacks:
            if b in bvis: continue
            comp = []; q = deque([b]); bvis.add(b)
            while q:
                u = q.popleft(); comp.append(divmod(u, 4)); ur, uc = divmod(u, 4)
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nr, nc = ur + dr, uc + dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr * 4 + nc
                        if v not in bvis and ((mask >> v) & 1):
                            bvis.add(v); q.append(v)
            shapes.append(canonical_shape(comp))
        if sorted(shapes) == target_bank:
            sols.append(blacks)
    return sols

L3 = canonical_shape([(0,0),(1,0),(1,1)])
I3 = canonical_shape([(0,0),(0,1),(0,2)])
O2 = canonical_shape([(0,0),(0,1)])
O1 = canonical_shape([(0,0)])

PUZZLES = {
    "ST-1": {"bank": [L3, O2, O1], "black": [1, 7], "white": [0, 2, 3, 5, 8]},
    "ST-2": {"bank": [I3, O2, O1], "black": [1, 2, 8, 12, 14], "white": [0, 9, 10, 11]},
}

if __name__ == "__main__":
    for pid, p in PUZZLES.items():
        sols = solve_statues(p["bank"], p["black"], p["white"])
        print(f"{pid}: SOLUTIONS={len(sols)} BLACK={sols[0] if sols else []}")
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
