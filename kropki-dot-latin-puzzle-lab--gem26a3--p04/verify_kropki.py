#!/usr/bin/env python3
"""Exhaustive uniqueness verifier (SOLUTIONS == 1) for 4x4 Kropki Dot puzzles."""

PUZZLES = [
    ([[0,1,2],[0,0,1],[2,0,0],[1,2,0]], [[0,0,1,2],[2,0,0,1],[1,2,0,0]], [[1,3,2,4],[4,1,3,2],[2,4,1,3],[3,2,4,1]]),
    ([[0,1,2],[0,0,1],[1,2,0],[2,0,0]], [[0,0,1,2],[1,1,1,1],[1,2,0,0]], [[1,3,2,4],[4,1,3,2],[3,2,4,1],[2,4,1,3]]),
]

def pair_ok(a, b, dot):
    is_w = abs(a - b) == 1
    is_b = (a == 2 * b) or (b == 2 * a)
    if dot == 0: return (not is_w) and (not is_b)
    return is_w if dot == 1 else is_b

def solve_all(hd, vd):
    sols = []
    g = [[0]*4 for _ in range(4)]
    ru = [0]*4; cu = [0]*4
    def bt(idx):
        if idx == 16:
            sols.append([r[:] for r in g]); return
        r, c = divmod(idx, 4)
        for v in (1, 2, 3, 4):
            b = 1 << v
            if (ru[r] & b) or (cu[c] & b): continue
            if c > 0 and not pair_ok(g[r][c-1], v, hd[r][c-1]): continue
            if r > 0 and not pair_ok(g[r-1][c], v, vd[r-1][c]): continue
            g[r][c] = v; ru[r] |= b; cu[c] |= b
            bt(idx + 1)
            ru[r] ^= b; cu[c] ^= b
    bt(0)
    return sols

if __name__ == "__main__":
    for idx, (hd, vd, expected) in enumerate(PUZZLES, 1):
        sols = solve_all(hd, vd)
        assert len(sols) == 1, f"Puzzle {idx}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"Puzzle {idx}: solution mismatch"
        print(f"[PASS] Kropki Puzzle {idx}: SOLUTIONS=1, matches embedded solution")
