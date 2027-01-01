#!/usr/bin/env python3
"""Exhaustive verifier for Rassi Silai 4x4 Path-Region Puzzle Lab (Batch 99 P03)."""
import sys

PUZZLES = [
    {
        "name": "Puzzle 1 — Stepped Twin Regions",
        "regions": [[1, 1, 1, 1], [1, 0, 1, 1], [1, 0, 0, 0], [1, 0, 0, 0]],
        "clues": [((2, 2), (3, 2))],
    },
    {
        "name": "Puzzle 2 — Split Corridor",
        "regions": [[0, 1, 1, 1], [0, 1, 1, 1], [0, 0, 0, 1], [0, 0, 0, 1]],
        "clues": [((2, 0), (3, 0))],
    },
]

def region_hamiltonian_paths(cells):
    cset = set(cells)
    n = len(cells)
    adj = {c: [] for c in cells}
    for r, c in cells:
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (r + dr, c + dc)
            if nb in cset:
                adj[(r, c)].append(nb)
    seen, res = set(), []
    def dfs(path, vis):
        if len(path) == n:
            edges = frozenset(tuple(sorted((path[i], path[i + 1]))) for i in range(n - 1))
            if edges not in seen:
                seen.add(edges)
                res.append((edges, tuple(sorted((path[0], path[-1])))))
            return
        for nb in adj[path[-1]]:
            if nb not in vis:
                vis.add(nb)
                path.append(nb)
                dfs(path, vis)
                path.pop()
                vis.remove(nb)
    for s in cells:
        dfs([s], {s})
    return res

def touch_8(a, b):
    return abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1

def solve(regions, clues):
    reg_cells = {}
    for r in range(4):
        for c in range(4):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    reg_ids = sorted(reg_cells)
    clue_set = {tuple(sorted(e)) for e in clues}
    reg_paths = {}
    for rid in reg_ids:
        cset = set(reg_cells[rid])
        req = {e for e in clue_set if e[0] in cset and e[1] in cset}
        reg_paths[rid] = [p for p in region_hamiltonian_paths(reg_cells[rid]) if req.issubset(p[0])]
    sols = []
    def bt(idx, chosen, all_eps):
        if idx == len(reg_ids):
            sols.append(dict(chosen))
            return
        rid = reg_ids[idx]
        for edges, eps in reg_paths[rid]:
            if any(touch_8(e1, e2) for e1 in eps for e2 in all_eps):
                continue
            chosen[rid] = (edges, eps)
            bt(idx + 1, chosen, all_eps + list(eps))
            del chosen[rid]
    bt(0, {}, [])
    return sols

def main():
    for p in PUZZLES:
        sols = solve(p["regions"], p["clues"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        assert len(sols) == 1, f"Expected unique solution for {p['name']}, got {len(sols)}"
        for rid, (edges, eps) in sorted(sols[0].items()):
            print(f"  Region {rid}: {len(edges)} edges, endpoints={eps}")
    print("ALL_RASSI_SILAI_VERIFIED_PASS")

if __name__ == "__main__":
    main()
