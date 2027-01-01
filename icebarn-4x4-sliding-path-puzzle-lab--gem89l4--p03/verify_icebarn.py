#!/usr/bin/env python3
"""Exact backtracking verifier for 4x4 Icebarn puzzles (SOLUTIONS=1)."""
import json

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

def solve_icebarn(n, start, start_dir, end, end_dir, ice, arrows, limit=2):
    solutions = []
    sr, sc = start
    visited = {(sr, sc)}
    used_arrows = set()
    if (sr, sc) in arrows and arrows[(sr, sc)] != start_dir:
        return []
    if (sr, sc) in arrows:
        used_arrows.add((sr, sc))

    def dfs(r, c, d, path):
        if len(solutions) >= limit:
            return
        if (r, c) == end and d == end_dir and len(used_arrows) == len(arrows):
            solutions.append(list(path))
            return
        dr, dc = DIRS[d]
        nr, nc = r + dr, c + dc
        if not (0 <= nr < n and 0 <= nc < n):
            return
        is_ice = (nr, nc) in ice
        if not is_ice and (nr, nc) in visited:
            return
        # On ice, cannot reuse the same directed step (avoid infinite loop)
        if is_ice:
            for i in range(len(path) - 1):
                if path[i] == (r, c) and path[i+1] == (nr, nc):
                    return
        # Next direction choices
        if is_ice:
            next_dirs = [d]
        elif (nr, nc) in arrows:
            next_dirs = [arrows[(nr, nc)]]
        else:
            next_dirs = ["U", "D", "L", "R"]
        added_vis = not is_ice
        if added_vis:
            visited.add((nr, nc))
        added_arr = (nr, nc) in arrows and (nr, nc) not in used_arrows
        if added_arr:
            used_arrows.add((nr, nc))
        path.append((nr, nc))
        for nd in next_dirs:
            # prevent immediate 180 reversal on non-ice
            if not is_ice and (DIRS[nd][0] == -dr and DIRS[nd][1] == -dc):
                continue
            dfs(nr, nc, nd, path)
        path.pop()
        if added_arr:
            used_arrows.remove((nr, nc))
        if added_vis:
            visited.remove((nr, nc))

    dfs(sr, sc, start_dir, [(sr, sc)])
    return solutions

PUZZLES = [
    {
        "id": "IB-1",
        "n": 4,
        "start": (0, 0), "start_dir": "D",
        "end": (0, 3), "end_dir": "U",
        "ice": {(1, 0), (2, 1), (1, 2)},
        "arrows": {(3, 0): "R", (2, 2): "U", (0, 2): "R", (2, 3): "D"},
    },
    {
        "id": "IB-2",
        "n": 4,
        "start": (0, 0), "start_dir": "R",
        "end": (3, 3), "end_dir": "D",
        "ice": {(0, 1), (1, 2), (2, 1)},
        "arrows": {(0, 2): "D", (2, 2): "L", (2, 0): "D", (3, 1): "R"},
    },
]

if __name__ == "__main__":
    out = {}
    for p in PUZZLES:
        sols = solve_icebarn(p["n"], p["start"], p["start_dir"], p["end"], p["end_dir"], p["ice"], p["arrows"], limit=3)
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        out[p["id"]] = {"solutions": len(sols), "path_len": len(sols[0]), "path": sols[0]}
        print(f"PASS {p['id']}: SOLUTIONS=1 path_len={len(sols[0])}")
