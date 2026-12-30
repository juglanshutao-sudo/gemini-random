#!/usr/bin/env python3
"""Exhaustive LITS tetromino region puzzle uniqueness verifier."""
from collections import deque
import sys

def canonical_tet(cells):
    best = None
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = [(c * sx, r * sy) if swap else (r * sx, c * sy) for r, c in cells]
                mr = min(p[0] for p in pts)
                mc = min(p[1] for p in pts)
                norm = tuple(sorted((p[0] - mr, p[1] - mc) for p in pts))
                if best is None or norm < best:
                    best = norm
    return best

SHAPES = {
    canonical_tet([(0, 0), (1, 0), (2, 0), (2, 1)]): "L",
    canonical_tet([(0, 0), (0, 1), (0, 2), (0, 3)]): "I",
    canonical_tet([(0, 0), (0, 1), (0, 2), (1, 1)]): "T",
    canonical_tet([(0, 0), (0, 1), (1, 1), (1, 2)]): "S",
    canonical_tet([(0, 0), (0, 1), (1, 0), (1, 1)]): "O",
}

PUZZLES = [
    {
        "name": "Puzzle 1 (5x5 Classic L-S-L-T)",
        "grid": [
            [2, 2, 3, 3, 3],
            [2, 1, 3, 3, 3],
            [2, 1, 1, 0, 0],
            [2, 1, 1, 1, 0],
            [2, 2, 0, 0, 0],
        ],
    },
    {
        "name": "Puzzle 2 (5x5 Classic I-I-S-L)",
        "grid": [
            [1, 3, 3, 3, 3],
            [1, 3, 0, 0, 0],
            [1, 3, 2, 2, 0],
            [1, 3, 2, 2, 0],
            [1, 2, 2, 0, 0],
        ],
    },
]

def solve_lits(grid):
    R, C = len(grid), len(grid[0])
    regions = {}
    for r in range(R):
        for c in range(C):
            regions.setdefault(grid[r][c], []).append((r, c))
    reg_ids = sorted(regions.keys())
    reg_choices = {}
    for rid in reg_ids:
        cells = set(regions[rid])
        found = set()
        for start in cells:
            stack = [frozenset([start])]
            seen = {frozenset([start])}
            while stack:
                cur = stack.pop()
                if len(cur) == 4:
                    t = SHAPES.get(canonical_tet(cur))
                    if t in ("L", "I", "T", "S"):
                        found.add((cur, t))
                    continue
                for r, c in cur:
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nb = (r + dr, c + dc)
                        if nb in cells and nb not in cur:
                            nxt = cur | {nb}
                            if nxt not in seen:
                                seen.add(nxt)
                                stack.append(nxt)
        reg_choices[rid] = sorted(found, key=lambda x: (x[1], sorted(x[0])))

    def has_2x2(shaded):
        for r in range(R - 1):
            for c in range(C - 1):
                if (r, c) in shaded and (r + 1, c) in shaded and (r, c + 1) in shaded and (r + 1, c + 1) in shaded:
                    return True
        return False

    def is_connected(shaded):
        if not shaded:
            return False
        s = next(iter(shaded))
        q = deque([s])
        vis = {s}
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in shaded and nb not in vis:
                    vis.add(nb)
                    q.append(nb)
        return len(vis) == len(shaded)

    sols = []
    chosen = {}
    cell_owner = {}

    def backtrack(idx, shaded):
        if idx == len(reg_ids):
            if is_connected(shaded):
                sols.append({k: (sorted(v[0]), v[1]) for k, v in chosen.items()})
            return
        rid = reg_ids[idx]
        for cells, t in reg_choices[rid]:
            ok = True
            for r, c in cells:
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (r + dr, c + dc)
                    if nb in cell_owner and cell_owner[nb] == t:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            new_shaded = shaded | cells
            if has_2x2(new_shaded):
                continue
            chosen[rid] = (cells, t)
            for cell in cells:
                cell_owner[cell] = t
            backtrack(idx + 1, new_shaded)
            del chosen[rid]
            for cell in cells:
                del cell_owner[cell]

    backtrack(0, set())
    return sols

def main():
    ok = True
    for p in PUZZLES:
        sols = solve_lits(p["grid"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        if len(sols) != 1:
            ok = False
        else:
            sol = sols[0]
            print("  Region tetrominoes:", {k: v[1] for k, v in sol.items()})
            shaded = sorted(cell for cells, _ in sol.values() for cell in cells)
            print("  Shaded cells:", shaded)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
