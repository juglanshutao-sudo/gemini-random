#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P03 Choco Banana 4x4 puzzles."""
PUZZLES = [('CB-1', {0: 6, 1: 6, 2: 6, 3: 10}), ('CB-2', {0: 6, 1: 6, 2: 8, 3: 2})]

def components(mask, target):
    vis = [False] * 16
    comps = []
    for i in range(16):
        if ((mask >> i) & 1) == target and not vis[i]:
            q = [i]; vis[i] = True; cells = []
            while q:
                u = q.pop(); cells.append(u)
                r, c = divmod(u, 4)
                for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr * 4 + nc
                        if not vis[v] and ((mask >> v) & 1) == target:
                            vis[v] = True; q.append(v)
            comps.append(cells)
    return comps

def is_rect(cells):
    rs = [c // 4 for c in cells]; cs = [c % 4 for c in cells]
    return len(cells) == (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1)

def solve(clues):
    sols = []
    for m in range(65536):
        blacks = components(m, 1)
        whites = components(m, 0)
        if not (all(is_rect(b) for b in blacks) and all(not is_rect(w) for w in whites)):
            continue
        sz = [0] * 16
        for comp in blacks + whites:
            for u in comp: sz[u] = len(comp)
        if all(sz[k] == v for k, v in clues.items()):
            sols.append([i for i in range(16) if (m >> i) & 1])
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve(clues)
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0] if sols else None}")
        assert len(sols) == 1
