#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for 4x4 Doppelblock levels DB-1 and DB-2."""
import itertools

ROW_PERMS = sorted(set(itertools.permutations([0, 0, 1, 2])))

def between_sum(seq):
    i1 = seq.index(0)
    i2 = seq.index(0, i1 + 1)
    return sum(seq[i1 + 1:i2])

LEVELS = [
    {"id": "DB-1", "rows": (0, 3, 0, 0), "cols": (0, 3, 0, 0), "givens": {(0, 2): 1},
     "expected": ((0, 0, 1, 2), (0, 1, 2, 0), (1, 2, 0, 0), (2, 0, 0, 1))},
    {"id": "DB-2", "rows": (0, 3, 0, 0), "cols": (0, 1, 0, 1), "givens": {},
     "expected": ((0, 0, 1, 2), (0, 1, 2, 0), (2, 0, 0, 1), (1, 2, 0, 0))},
]

def solve(lvl):
    sols = []
    for r0 in ROW_PERMS:
        if between_sum(r0) != lvl["rows"][0]: continue
        for r1 in ROW_PERMS:
            if between_sum(r1) != lvl["rows"][1]: continue
            if any(r0[c] == r1[c] != 0 for c in range(4)): continue
            for r2 in ROW_PERMS:
                if between_sum(r2) != lvl["rows"][2]: continue
                if any(r2[c] in (r0[c], r1[c]) and r2[c] != 0 for c in range(4)): continue
                r3 = []
                ok = True
                for c in range(4):
                    col = [r0[c], r1[c], r2[c]]
                    xs = col.count(0)
                    if xs > 2: ok = False; break
                    rem = [0] * (2 - xs) + [d for d in (1, 2) if d not in col]
                    if len(rem) != 1: ok = False; break
                    r3.append(rem[0])
                if not ok: continue
                r3 = tuple(r3)
                if r3 not in ROW_PERMS or between_sum(r3) != lvl["rows"][3]: continue
                g = (r0, r1, r2, r3)
                if any(between_sum([g[r][c] for r in range(4)]) != lvl["cols"][c] for c in range(4)): continue
                if any(g[r][c] != v for (r, c), v in lvl["givens"].items()): continue
                sols.append(g)
    return sols

if __name__ == "__main__":
    for lvl in LEVELS:
        sols = solve(lvl)
        assert len(sols) == 1 and sols[0] == lvl["expected"], f"{lvl['id']} failed: {len(sols)} sols"
        print(f"[PASS] {lvl['id']}: SOLUTIONS=1 (unique, matches expected)")
