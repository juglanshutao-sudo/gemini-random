#!/usr/bin/env python3
"""Exhaustive 2^16 uniqueness verifier for P03 Sukoro 4x4 puzzles."""
from collections import deque

PUZZLES = [
    ("SUK-1", {5: 1, 6: 3, 10: 2, 11: 3}),
    ("SUK-2", {5: 1, 8: 2, 9: 3, 14: 1}),
]

def solve_sukoro(clues: dict):
    sols = []
    for mask in range(1, 1 << 16):
        cells = [i for i in range(16) if (mask >> i) & 1]
        if any(not ((mask >> k) & 1) for k in clues):
            continue
        q = deque([cells[0]])
        seen = {cells[0]}
        while q:
            u = q.popleft()
            r, c = divmod(u, 4)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if ((mask >> v) & 1) and v not in seen:
                        seen.add(v); q.append(v)
        if len(seen) != len(cells):
            continue
        deg = {}
        ok = True
        for u in cells:
            r, c = divmod(u, 4)
            cnt = sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1))
                      if 0 <= r+dr < 4 and 0 <= c+dc < 4 and ((mask >> ((r+dr)*4 + c+dc)) & 1))
            if cnt == 0:
                ok = False; break
            deg[u] = cnt
        if not ok or any(deg[k] != v for k, v in clues.items()):
            continue
        for u in cells:
            r, c = divmod(u, 4)
            for dr, dc in ((1, 0), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if v in deg and deg[v] == deg[u]:
                        ok = False; break
            if not ok: break
        if ok:
            sols.append(deg)
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_sukoro(clues)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} BOARD={sols[0]}")
