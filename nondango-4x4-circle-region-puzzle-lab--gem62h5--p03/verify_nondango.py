#!/usr/bin/env python3
"""Exhaustive verifier for P03 Nondango 4x4 puzzles."""

PUZZLES = [
    {"name": "ND-1", "regions": [0, 0, 1, 1, 0, 0, 1, 1, 2, 2, 3, 3, 2, 2, 3, 3], "circles": [0, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14]},
    {"name": "ND-2", "regions": [0, 0, 0, 1, 0, 2, 1, 1, 2, 2, 3, 1, 2, 3, 3, 3], "circles": [0, 1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 15]},
]

def solve(regions, circles):
    cset = set(circles)
    by_reg = {}
    for idx in circles:
        by_reg.setdefault(regions[idx], []).append(idx)
    rkeys = sorted(by_reg.keys())
    sols = []
    chosen = set()
    def ok():
        color = {idx: (1 if idx in chosen else 0) for idx in cset}
        for r in range(4):
            for c in range(4):
                u = r * 4 + c
                if u not in color:
                    continue
                col = color[u]
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    r2, c2 = r + 2 * dr, c + 2 * dc
                    if 0 <= r2 < 4 and 0 <= c2 < 4:
                        if color.get((r + dr) * 4 + (c + dc)) == col and color.get(r2 * 4 + c2) == col:
                            return False
        return True
    def bt(k):
        if k == len(rkeys):
            if ok():
                sols.append(sorted(chosen))
            return
        for idx in by_reg[rkeys[k]]:
            chosen.add(idx); bt(k + 1); chosen.remove(idx)
    bt(0)
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        s = solve(p["regions"], p["circles"])
        assert len(s) == 1, f"{p['name']} expected 1 solution, got {len(s)}"
        print(f"{p['name']}: SOLUTIONS=1 BLACK={s[0]}")
