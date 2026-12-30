#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Batch 45 P03 Araf 4x4 puzzles."""

PUZZLES = {
    "ARAF-1": {(0,0):1,(0,1):3,(0,2):1,(0,3):3,(1,0):2,(2,0):4,(1,1):3,(2,2):5,(3,0):4,(3,3):6},
    "ARAF-2": {(0,0):1,(1,0):3,(0,1):2,(0,3):4,(2,0):2,(3,1):4,(1,2):3,(2,3):5,(3,2):3,(3,3):5},
}

def solve_araf(clues):
    N = 4
    sols = []
    grid = [[-1]*N for _ in range(N)]
    def neighbors(r, c):
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < N and 0 <= nc < N:
                yield nr, nc
    def backtrack(reg_id):
        if len(sols) > 1:
            return
        first = None
        for r in range(N):
            for c in range(N):
                if grid[r][c] == -1:
                    first = (r, c); break
            if first: break
        if first is None:
            sols.append([row[:] for row in grid])
            return
        seen = set()
        def grow(reg_cells, frontier, found):
            if len(sols) > 1: return
            if len(found) == 2:
                v1, v2 = clues[found[0]], clues[found[1]]
                lo, hi = min(v1, v2), max(v1, v2)
                if lo < len(reg_cells) < hi:
                    for rr, cc in reg_cells: grid[rr][cc] = reg_id
                    backtrack(reg_id + 1)
                    for rr, cc in reg_cells: grid[rr][cc] = -1
                if len(reg_cells) >= hi - 1: return
            if len(found) > 2 or len(reg_cells) >= 9: return
            for nxt in sorted(frontier):
                nr = reg_cells | {nxt}
                k = frozenset(nr)
                if k in seen: continue
                seen.add(k)
                nf = found + ([nxt] if nxt in clues else [])
                if len(nf) <= 2:
                    nfront = (frontier - {nxt}) | {nb for nb in neighbors(*nxt) if grid[nb[0]][nb[1]] == -1 and nb not in nr}
                    grow(nr, nfront, nf)
        seen.add(frozenset({first}))
        grow({first}, {nb for nb in neighbors(*first) if grid[nb[0]][nb[1]] == -1}, [first] if first in clues else [])
    backtrack(0)
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve_araf(clues)
        print(f"{name}: SOLUTIONS={len(sols)}")
        assert len(sols) == 1, f"{name} is not unique!"
    print("ALL ARAF PUZZLES VERIFIED UNIQUE.")
