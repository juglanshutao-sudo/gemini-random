#!/usr/bin/env python3
"""Backtracking unique-solution verifier for Castle Wall 4x4 puzzles."""

N = 4
def nbrs(r, c):
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r+dr, c+dc
        if 0 <= nr < N and 0 <= nc < N:
            yield (nr, nc)

def all_cycles():
    cycles = []
    cells = [(r,c) for r in range(N) for c in range(N)]
    for i, start in enumerate(cells):
        allowed = set(cells[i:])
        path = [start]; vis = {start}
        def bt(u):
            if len(path) >= 4 and start in nbrs(*u) and path[1] < path[-1]:
                cycles.append(list(path))
            for v in nbrs(*u):
                if v in allowed and v not in vis:
                    vis.add(v); path.append(v); bt(v); path.pop(); vis.remove(v)
        bt(start)
    return cycles

def cycle_edges(cyc):
    return {(min(cyc[i], cyc[(i+1)%len(cyc)]), max(cyc[i], cyc[(i+1)%len(cyc)])) for i in range(len(cyc))}

def is_inside(cell, es):
    r, c = cell
    return sum(1 for c2 in range(c) if ((r, c2), (r+1, c2)) in es) % 2 == 1

def ray_seg_count(cell, d, es):
    r, c = cell
    dr, dc = {"U":(-1,0), "D":(1,0), "L":(0,-1), "R":(0,1)}[d]
    cnt = 0; nr, nc = r + dr, c + dc
    while 0 <= nr < N and 0 <= nc < N:
        r2, c2 = nr + dr, nc + dc
        if 0 <= r2 < N and 0 <= c2 < N:
            if (min((nr,nc),(r2,c2)), max((nr,nc),(r2,c2))) in es:
                cnt += 1
        nr, nc = r2, c2
    return cnt

def solve_castle(clues, cycles):
    sols = []
    for cyc in cycles:
        s = set(cyc)
        if any(u in s for u in clues): continue
        es = cycle_edges(cyc)
        ok = True
        for u, (side, d, cnt) in clues.items():
            if ("W" if is_inside(u, es) else "B") != side or ray_seg_count(u, d, es) != cnt:
                ok = False; break
        if ok:
            sols.append(cyc)
    return sols

PUZZLES = {
    "CW-1": {(0, 2): ("B", "D", 2), (2, 1): ("W", "U", 1)},
    "CW-2": {(0, 2): ("B", "D", 1), (1, 3): ("B", "D", 1), (2, 1): ("W", "U", 1)},
}

if __name__ == "__main__":
    cycs = all_cycles()
    for name, clues in PUZZLES.items():
        sols = solve_castle(clues, cycs)
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} loop_len={len(sols[0])}")
    print("ALL CASTLE WALL PUZZLES VERIFIED UNIQUE.")
