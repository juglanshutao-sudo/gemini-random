#!/usr/bin/env python3
"""Backtracking unique-solution verifier for Balance Loop 4x4 puzzles."""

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

def arm_lengths(cyc, u):
    idx = cyc.index(u); L = len(cyc)
    def trace(step):
        dr = cyc[(idx + step) % L][0] - u[0]
        dc = cyc[(idx + step) % L][1] - u[1]
        cnt = 1; cur = (idx + step) % L
        while True:
            nxt = (cur + step) % L
            if cyc[nxt][0] - cyc[cur][0] == dr and cyc[nxt][1] - cyc[cur][1] == dc:
                cnt += 1; cur = nxt
            else:
                break
        return cnt
    return trace(1), trace(-1)

def solve_balance(clues, cycles):
    sols = []
    for cyc in cycles:
        cset = set(cyc)
        ok = True
        for u, (col, tot) in clues.items():
            if u not in cset: ok = False; break
            a, b = arm_lengths(cyc, u)
            if (col == "W" and a != b) or (col == "B" and a == b): ok = False; break
            if tot is not None and a + b != tot: ok = False; break
        if ok:
            sols.append(cyc)
    return sols

PUZZLES = {
    "BAL-1": {(1, 1): ("W", 2), (0, 0): ("B", 4), (2, 1): ("W", 4)},
    "BAL-2": {(2, 1): ('B', 3), (3, 1): ('W', 2), (3, 0): ('B', 5)},
}

if __name__ == "__main__":
    cycs = all_cycles()
    for name, clues in PUZZLES.items():
        sols = solve_balance(clues, cycs)
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} loop_len={len(sols[0])} cyc={sols[0]}")
    print("ALL BALANCE LOOP PUZZLES VERIFIED UNIQUE.")
