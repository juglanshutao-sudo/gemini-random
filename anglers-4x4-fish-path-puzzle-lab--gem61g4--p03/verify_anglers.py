#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Anglers 4x4 (P03, gem61g4).
Rules:
  - 4x4 grid has K numbered anglers (cell, length L) and K fish cells.
  - Each angler connects to a distinct fish via an orthogonal simple path of exact edge-length L
    (visiting L+1 cells total, starting at angler cell and ending at fish cell).
  - All paths are vertex-disjoint (no shared cells, no crossings).
  - Every cell on the 4x4 board is covered (full-cover variant) OR exact unique path assignment.
"""

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]

PUZZLES = [{'id': 'ANG-1', 'anglers': [(0, 0, 4), (0, 3, 2), (1, 3, 3), (3, 0, 3)], 'fish': [(2, 0), (1, 2), (2, 1), (3, 3)], 'full_cover': True}, {'id': 'ANG-2', 'anglers': [(0, 0, 5), (0, 1, 2), (1, 1, 3), (2, 2, 2)], 'fish': [(2, 1), (0, 3), (2, 3), (3, 3)], 'full_cover': True}]

def solve_anglers(puz):
    anglers = puz["anglers"]
    fish_set = set(puz["fish"])
    angler_set = {(r, c) for r, c, _ in anglers}
    # Enumerate simple paths of exact edge-length L from each angler to any fish
    all_paths = []
    for r0, c0, L in anglers:
        paths = []
        def dfs(r, c, path):
            if len(path) - 1 == L:
                if (r, c) in fish_set:
                    paths.append(tuple(path))
                return
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < 4 and 0 <= nc < 4):
                    continue
                if (nr, nc) in path:
                    continue
                if (nr, nc) in angler_set:
                    continue
                if (nr, nc) in fish_set and len(path) != L:
                    continue
                dfs(nr, nc, path + [(nr, nc)])
        dfs(r0, c0, [(r0, c0)])
        all_paths.append(paths)

    sols = []
    def assign(idx, used_cells, chosen):
        if idx == len(anglers):
            if not puz.get("full_cover") or len(used_cells) == 16:
                sols.append(list(chosen))
            return
        for p in all_paths[idx]:
            pset = set(p)
            if pset & used_cells:
                continue
            chosen.append(p)
            assign(idx + 1, used_cells | pset, chosen)
            chosen.pop()
    assign(0, set(), [])
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_anglers(p)
        print(f"{p['id']}: SOLUTIONS={len(sols)}")
        if len(sols) == 1:
            print("  UNIQUE:", sols[0])
