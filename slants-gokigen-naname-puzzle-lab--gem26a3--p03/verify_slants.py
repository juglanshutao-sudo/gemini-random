#!/usr/bin/env python3
"""Exhaustive uniqueness verifier (SOLUTIONS == 1) for 4x4 Slants puzzles."""

PUZZLES = [
    (
        [[1, None, None, None, None], [None, 1, None, 3, None], [None, None, None, 3, None], [None, None, 3, None, None], [None, 2, None, 0, None]],
        ["\\\\\\/", "\\///", "\\\\/\\", "\\//\\"],
    ),
    (
        [[None, 1, None, None, None], [2, None, 2, 1, None], [None, 2, None, 1, None], [None, 2, 3, None, None], [None, None, None, 1, None]],
        ["///\\", "\\\\\\\\", "\\\\\\/", "//\\\\"],
    ),
]

def has_cycle(board):
    p = list(range(25))
    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    for r in range(4):
        for c in range(4):
            ch = board[r][c]
            u, v = (r*5+c, (r+1)*5+c+1) if ch == '\\' else ((r+1)*5+c, r*5+c+1)
            ru, rv = find(u), find(v)
            if ru == rv:
                return True
            p[ru] = rv
    return False

def solve_all(clues):
    sols = []
    board = [['']*4 for _ in range(4)]
    deg = [[0]*5 for _ in range(5)]
    rem = [[0]*5 for _ in range(5)]
    for r in range(4):
        for c in range(4):
            for vr, vc in ((r,c),(r+1,c),(r,c+1),(r+1,c+1)):
                rem[vr][vc] += 1
    def bt(idx):
        if idx == 16:
            if not has_cycle(board):
                sols.append([''.join(row) for row in board])
            return
        r, c = divmod(idx, 4)
        verts = ((r,c),(r,c+1),(r+1,c),(r+1,c+1))
        for vr, vc in verts: rem[vr][vc] -= 1
        for ch in ('/', '\\'):
            board[r][c] = ch
            touched = ((r+1,c),(r,c+1)) if ch == '/' else ((r,c),(r+1,c+1))
            for vr, vc in touched: deg[vr][vc] += 1
            ok = all(clues[vr][vc] is None or (deg[vr][vc] <= clues[vr][vc] <= deg[vr][vc] + rem[vr][vc]) for vr, vc in verts)
            if ok: bt(idx + 1)
            for vr, vc in touched: deg[vr][vc] -= 1
        for vr, vc in verts: rem[vr][vc] += 1
    bt(0)
    return sols

if __name__ == "__main__":
    for idx, (clues, expected) in enumerate(PUZZLES, 1):
        sols = solve_all(clues)
        assert len(sols) == 1, f"Puzzle {idx}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"Puzzle {idx}: solution mismatch"
        print(f"[PASS] Slants Puzzle {idx}: SOLUTIONS=1, matches embedded solution")
