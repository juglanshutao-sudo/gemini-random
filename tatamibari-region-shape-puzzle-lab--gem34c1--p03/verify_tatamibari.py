#!/usr/bin/env python3
"""Exact backtracking unique-solution verifier for P03 Tatamibari 4x4 levels."""
def solve_tatamibari(H, W, clues):
    grid = [[-1] * W for _ in range(H)]
    sols = []
    def bt(rid):
        pos = None
        for r in range(H):
            for c in range(W):
                if grid[r][c] == -1:
                    pos = (r, c); break
            if pos: break
        if pos is None:
            for r in range(H - 1):
                for c in range(W - 1):
                    if len({grid[r][c], grid[r][c+1], grid[r+1][c], grid[r+1][c+1]}) == 4:
                        return
            sols.append([row[:] for row in grid])
            return
        if len(sols) >= 2:
            return
        r0, c0 = pos
        for r1 in range(r0, H):
            for c1 in range(c0, W):
                ok, found = True, []
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        if grid[rr][cc] != -1:
                            ok = False; break
                        if (rr, cc) in clues:
                            found.append(clues[(rr, cc)])
                    if not ok: break
                if not ok or len(found) != 1:
                    continue
                h, w, sym = r1 - r0 + 1, c1 - c0 + 1, found[0]
                if (sym == '+' and h != w) or (sym == '-' and not (w > h)) or (sym == '|' and not (h > w)):
                    continue
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        grid[rr][cc] = rid
                bt(rid + 1)
                for rr in range(r0, r1 + 1):
                    for cc in range(c0, c1 + 1):
                        grid[rr][cc] = -1
    bt(0)
    return sols

L1 = {(0, 0): '|', (0, 3): '-', (1, 2): '+', (3, 3): '|', (3, 0): '-'}
swap = {'-': '|', '|': '-', '+': '+'}
L2 = {(c, 3 - r): swap[s] for (r, c), s in L1.items()}
for idx, cl in enumerate([L1, L2], 1):
    sols = solve_tatamibari(4, 4, cl)
    assert len(sols) == 1, f"Level {idx} has {len(sols)} solutions"
    print(f"Tatamibari Level {idx}: SOLUTIONS=1 VERIFIED")
