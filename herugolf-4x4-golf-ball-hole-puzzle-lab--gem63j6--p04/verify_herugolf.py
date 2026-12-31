#!/usr/bin/env python3
"""Exact backtracking verifier for 4x4 Herugolf (Nikoli golf-ball-to-hole) puzzles."""
from __future__ import annotations
import json
import sys


def solve_herugolf(
    n: int,
    balls: list[tuple[int, int, int]],
    holes: list[tuple[int, int]],
    water: list[tuple[int, int]],
) -> list[list[list[tuple[int, int]]]]:
    water_set = set(water)
    hole_set = set(holes)
    ball_starts = set((r, c) for r, c, _ in balls)
    sols: list[list[list[tuple[int, int]]]] = []

    def gen_paths(r: int, c: int, k: int, visited: frozenset[tuple[int, int]]):
        if (r, c) in hole_set:
            yield visited, [(r, c)], (r, c)
            return
        if k == 0:
            return
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr * k, c + dc * k
            if not (0 <= nr < n and 0 <= nc < n):
                continue
            if (nr, nc) in water_set:
                continue
            step_cells = [(r + dr * s, c + dc * s) for s in range(1, k + 1)]
            if any(cell in visited for cell in step_cells):
                continue
            if any(cell in hole_set for cell in step_cells[:-1]):
                continue
            new_vis = visited | frozenset(step_cells)
            for final_vis, rest_pts, end_h in gen_paths(nr, nc, k - 1, new_vis):
                yield final_vis, [(r, c)] + rest_pts, end_h

    all_ball_paths = []
    for r, c, k in balls:
        other_starts = ball_starts - {(r, c)}
        paths_i = []
        for vis, pts, eh in gen_paths(r, c, k, frozenset({(r, c)})):
            if vis & other_starts:
                continue
            paths_i.append((vis, pts, eh))
        all_ball_paths.append(paths_i)

    def bt(idx: int, used_cells: set[tuple[int, int]], used_holes: set[tuple[int, int]], chosen: list[list[tuple[int, int]]]):
        if len(sols) > 2:
            return
        if idx == len(balls):
            if len(used_holes) == len(holes):
                sols.append(list(chosen))
            return
        for vis, pts, eh in all_ball_paths[idx]:
            if eh in used_holes or (vis & used_cells):
                continue
            chosen.append(pts)
            bt(idx + 1, used_cells | set(vis), used_holes | {eh}, chosen)
            chosen.pop()

    bt(0, set(), set(), [])
    return sols


PUZZLES = [
    {
        "id": "HG-1",
        "name": "双球绕水对称果岭 (4×4)",
        "n": 4,
        "balls": [(0, 0, 2), (3, 3, 2)],
        "holes": [(2, 1), (1, 2)],
        "water": [(0, 2), (3, 1)],
    },
    {
        "id": "HG-2",
        "name": "越水三杆进阶果岭 (4×4)",
        "n": 4,
        "balls": [(0, 0, 3), (3, 0, 2)],
        "holes": [(2, 2), (1, 1)],
        "water": [(0, 1), (3, 2)],
    },
]


def main() -> int:
    summary = []
    for pz in PUZZLES:
        sols = solve_herugolf(pz["n"], pz["balls"], pz["holes"], pz["water"])
        if len(sols) != 1:
            print(f"FAIL {pz['id']}: expected 1 unique solution, got {len(sols)}", file=sys.stderr)
            return 1
        summary.append({
            "id": pz["id"],
            "solutions": len(sols),
            "paths": [[[r, c] for r, c in path] for path in sols[0]],
        })
    print(json.dumps({"status": "PASS", "puzzles": summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
