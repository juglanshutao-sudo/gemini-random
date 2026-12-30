#!/usr/bin/env python3
"""Exact solver & uniqueness verifier for Norinori puzzles (Batch 27 P03)."""
PUZZLES = [
    {
        "name": "Puzzle 1 (4x4, 4 regions)",
        "regions": [[2, 2, 2, 0], [2, 1, 0, 0], [3, 1, 1, 0], [3, 1, 1, 0]],
        "sol": [[1, 1, 0, 1], [0, 0, 0, 1], [1, 0, 1, 0], [1, 0, 1, 0]],
    },
    {
        "name": "Puzzle 2 (4x4, 4 regions)",
        "regions": [[3, 3, 3, 3], [1, 1, 3, 0], [2, 1, 1, 0], [2, 2, 2, 0]],
        "sol": [[0, 0, 1, 1], [1, 1, 0, 0], [0, 0, 0, 1], [1, 1, 0, 1]],
    },
]

def count_solutions(regions):
    n = len(regions)
    reg_cells = {}
    for r in range(n):
        for c in range(n):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    sols = []
    for mask in range(1 << (n * n)):
        ok = True
        for cells in reg_cells.values():
            if sum((mask >> (r * n + c)) & 1 for r, c in cells) != 2:
                ok = False; break
        if not ok: continue
        for r in range(n):
            for c in range(n):
                if (mask >> (r * n + c)) & 1:
                    adj = sum(
                        1 for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                        if 0 <= r + dr < n and 0 <= c + dc < n and ((mask >> ((r + dr) * n + (c + dc))) & 1)
                    )
                    if adj != 1:
                        ok = False; break
            if not ok: break
        if ok:
            sols.append([[(mask >> (r * n + c)) & 1 for c in range(n)] for r in range(n)])
    return sols

for p in PUZZLES:
    sols = count_solutions(p["regions"])
    assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
    assert sols[0] == p["sol"], f"{p['name']} solution mismatch"
    print(f"[PASS] Norinori {p['name']}: SOLUTIONS=1, matches embedded solution.")
