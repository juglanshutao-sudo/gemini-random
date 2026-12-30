#!/usr/bin/env python3
"""Backtracking unique-solution verifier for Country Road 4x4 puzzles."""

N = 4
PUZZLES = [
    ("CR-1",
     [[0,0,1,1],[0,2,2,1],[3,2,4,4],[3,3,4,4]],
     {0: 3, 1: 1, 2: 2, 3: 3, 4: 3}),
    ("CR-2",
     [[0,0,0,1],[2,2,0,1],[2,3,3,1],[2,3,4,4]],
     {0: 3, 1: 2, 2: 3, 4: 2}),
]

def nbrs(r, c):
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r+dr, c+dc
        if 0 <= nr < N and 0 <= nc < N:
            yield (nr, nc)

def solve_country_road(regions, reg_clues):
    all_regs = {regions[r][c] for r in range(N) for c in range(N)}
    sols = []
    cells = [(r,c) for r in range(N) for c in range(N)]
    for i, start in enumerate(cells):
        allowed = set(cells[i:])
        path = [start]
        visited = {start}
        def bt(u):
            if len(path) >= 4 and start in nbrs(*u) and path[1] < path[-1]:
                ok = True
                for r in range(N):
                    for c in range(N):
                        if (r,c) not in visited:
                            for nr,nc in nbrs(r,c):
                                if (nr,nc) not in visited and regions[nr][nc] != regions[r][c]:
                                    ok = False; break
                        if not ok: break
                    if not ok: break
                if ok:
                    rcnt = {}
                    for cell in path:
                        rg = regions[cell[0]][cell[1]]
                        rcnt[rg] = rcnt.get(rg, 0) + 1
                    if set(rcnt.keys()) == all_regs and all(rcnt[rg] == v for rg, v in reg_clues.items()):
                        trans = sum(1 for k in range(len(path)) if regions[path[k][0]][path[k][1]] != regions[path[(k+1)%len(path)][0]][path[(k+1)%len(path)][1]])
                        if trans == len(all_regs):
                            sols.append(list(path))
            for v in nbrs(*u):
                if v in allowed and v not in visited:
                    visited.add(v); path.append(v); bt(v); path.pop(); visited.remove(v)
        bt(start)
    return sols

if __name__ == "__main__":
    for name, reg, clues in PUZZLES:
        sols = solve_country_road(reg, clues)
        assert len(sols) == 1, f"{name} must have unique solution, got {len(sols)}!"
        print(f"{name}: SOLUTIONS={len(sols)} loop_len={len(sols[0])}")
    print("ALL COUNTRY ROAD PUZZLES VERIFIED UNIQUE.")
