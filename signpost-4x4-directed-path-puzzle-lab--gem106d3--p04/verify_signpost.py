#!/usr/bin/env python3
"""Exhaustive backtracking verifier for Signpost 4x4 Directed Hamiltonian Path Puzzles."""
DIRS = {
    "N": (-1, 0), "NE": (-1, 1), "E": (0, 1), "SE": (1, 1),
    "S": (1, 0), "SW": (1, -1), "W": (0, -1), "NW": (-1, -1), "END": (0, 0),
}

PUZZLES = {
    "SP-1": {
        "arrows": ["S", "SW", "END", "W", "E", "NW", "SE", "W", "E", "SE", "SE", "NW", "NE", "NW", "W", "N"],
        "givens": {1: 7, 16: 2},
    },
    "SP-2": {
        "arrows": ["S", "SE", "S", "S", "NE", "NW", "E", "N", "NE", "NW", "NW", "NW", "NE", "END", "N", "W"],
        "givens": {1: 8, 16: 13},
    },
}

def reachable(idx, dname):
    if dname == "END":
        return []
    r, c = divmod(idx, 4)
    dr, dc = DIRS[dname]
    out = []
    nr, nc = r + dr, c + dc
    while 0 <= nr < 4 and 0 <= nc < 4:
        out.append(nr * 4 + nc)
        nr += dr; nc += dc
    return out

def solve_signpost(arrows, givens):
    adj = [reachable(i, arrows[i]) for i in range(16)]
    used = [False] * 16
    path = [None] * 16
    sols = []

    def dfs(step, cur):
        if len(sols) >= 2:
            return
        if step == 16:
            if arrows[cur] == "END":
                sols.append(path[:])
            return
        nxt_req = givens.get(step + 1)
        for nb in adj[cur]:
            if used[nb]:
                continue
            if nxt_req is not None and nb != nxt_req:
                continue
            if nxt_req is None and nb in givens.values():
                continue
            used[nb] = True
            path[step] = nb
            dfs(step + 1, nb)
            used[nb] = False

    start = givens[1]
    used[start] = True
    path[0] = start
    dfs(1, start)
    return sols

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = solve_signpost(pz["arrows"], pz["givens"])
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"SIGNPOST {name}: SOLUTIONS=1 PATH={sols[0]}")
