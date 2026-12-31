#!/usr/bin/env python3
"""Exact exhaustive verifier over all 213 simple 4x4 grid cycles for Moon-or-Sun puzzles."""

PUZZLES = {
    "MS-1": {
        "regions": [
            0, 0, 1, 1,
            0, 0, 1, 1,
            2, 2, 3, 3,
            2, 2, 3, 3,
        ],
        "symbols": {0: "M", 2: "S", 3: "S", 5: "S", 7: "M", 8: "S", 10: "M", 13: "M", 15: "S"},
    },
    "MS-2": {
        "regions": [
            0, 0, 0, 1,
            0, 2, 1, 1,
            2, 2, 3, 1,
            2, 3, 3, 3,
        ],
        "symbols": {0: "M", 1: "M", 2: "M", 3: "S", 5: "M", 6: "M", 8: "S", 10: "S", 11: "S", 12: "S", 13: "M", 15: "M"},
    },
}


def all_4x4_cycles():
    adj = [[] for _ in range(16)]
    edges = []
    for r in range(4):
        for c in range(3):
            u, v = r * 4 + c, r * 4 + c + 1
            eid = len(edges)
            edges.append((u, v))
            adj[u].append((v, eid))
            adj[v].append((u, eid))
    for r in range(3):
        for c in range(4):
            u, v = r * 4 + c, (r + 1) * 4 + c
            eid = len(edges)
            edges.append((u, v))
            adj[u].append((v, eid))
            adj[v].append((u, eid))
    cycles = []
    for start in range(16):
        def dfs(u, vis, path, emask):
            for v, eid in adj[u]:
                if v == start and len(path) >= 4:
                    if path[1] < path[-1]:
                        cycles.append((tuple(path), emask | (1 << eid)))
                elif v > start and not (vis & (1 << v)):
                    dfs(v, vis | (1 << v), path + [v], emask | (1 << eid))
        dfs(start, 1 << start, [start], 0)
    return cycles


def solve_moonsun(reg_grid, symbols):
    regions = {}
    for i, r in enumerate(reg_grid):
        regions.setdefault(r, []).append(i)
    n_reg = len(regions)
    reg_M = {rid: {u for u in cells if symbols.get(u) == "M"} for rid, cells in regions.items()}
    reg_S = {rid: {u for u in cells if symbols.get(u) == "S"} for rid, cells in regions.items()}
    sols = []
    for path, emask in all_4x4_cycles():
        seq = [reg_grid[u] for u in path]
        rot = next((i for i in range(len(seq)) if seq[i] != seq[i - 1]), 0)
        seq = seq[rot:] + seq[:rot]
        rpath = path[rot:] + path[:rot]
        runs = []
        i = 0
        while i < len(seq):
            j = i
            while j < len(seq) and seq[j] == seq[i]:
                j += 1
            runs.append((seq[i], set(rpath[i:j])))
            i = j
        if len(runs) != n_reg or len({r for r, _ in runs}) != n_reg:
            continue
        ok_alt = False
        for sk in ("M", "S"):
            ok = True
            for idx, (rid, vset) in enumerate(runs):
                k = sk if idx % 2 == 0 else ("S" if sk == "M" else "M")
                if k == "M":
                    if not reg_M[rid].issubset(vset) or (vset & reg_S[rid]):
                        ok = False
                        break
                else:
                    if not reg_S[rid].issubset(vset) or (vset & reg_M[rid]):
                        ok = False
                        break
            if ok:
                ok_alt = True
                break
        if ok_alt:
            sols.append((path, emask))
    return sols


if __name__ == "__main__":
    for pid, puz in PUZZLES.items():
        sols = solve_moonsun(puz["regions"], puz["symbols"])
        assert len(sols) == 1, f"{pid} expected 1 solution, got {len(sols)}"
        print(f"{pid}: SOLUTIONS={len(sols)} path={sols[0][0]} emask={sols[0][1]}")
