#!/usr/bin/env python3
"""Verify uniqueness of both 4x4 Tilepaint puzzles via exhaustive region-mask search."""
PUZZLES = [
    ("TP-1", [[0,0,1,1],[0,2,2,1],[3,2,4,5],[3,3,4,5]], [4,2,0,0], [2,1,1,2],
     [[1,1,1,1],[1,0,0,1],[0,0,0,0],[0,0,0,0]]),
    ("TP-2", [[0,1,1,2],[0,0,3,2],[4,5,3,3],[4,5,5,6]], [4,3,0,0], [2,2,1,2],
     [[1,1,1,1],[1,1,0,1],[0,0,0,0],[0,0,0,0]]),
]

for name, rooms, rc, cc, sol in PUZZLES:
    rids = sorted({rooms[r][c] for r in range(4) for c in range(4)})
    sols = []
    for mask in range(1 << len(rids)):
        shaded = {rids[i] for i in range(len(rids)) if (mask >> i) & 1}
        g = [[1 if rooms[r][c] in shaded else 0 for c in range(4)] for r in range(4)]
        if [sum(g[r]) for r in range(4)] == rc and [sum(g[r][c] for r in range(4)) for c in range(4)] == cc:
            sols.append(g)
    assert len(sols) == 1 and sols[0] == sol, f"{name} failed uniqueness: {len(sols)}"
    print(f"[PASS] {name}: unique 4x4 Tilepaint solution verified")
