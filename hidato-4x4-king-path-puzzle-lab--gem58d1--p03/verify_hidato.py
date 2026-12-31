#!/usr/bin/env python3
"""Exhaustive backtracking verifier for 4x4 Hidato (King-Move 1..16 chain) puzzles."""

PUZZLES = [
    {"name": "HD-1", "clues": {0: 1, 5: 3, 3: 5, 6: 7, 11: 9, 8: 15, 12: 16}},
    {"name": "HD-2", "clues": {0: 1, 4: 2, 8: 3, 9: 5, 1: 7, 6: 9, 13: 11, 15: 13, 7: 15, 3: 16}},
]

def solve_hidato(clues):
    val_to_pos = {v: pos for pos, v in clues.items()}
    grid = [0] * 16
    for pos, v in clues.items():
        grid[pos] = v
    sols = []
    def dfs(num, pos):
        if num == 16:
            sols.append(grid[:]); return
        nxt = num + 1
        r, c = divmod(pos, 4)
        if nxt in val_to_pos:
            npos = val_to_pos[nxt]
            nr, nc = divmod(npos, 4)
            if max(abs(r - nr), abs(c - nc)) == 1:
                dfs(nxt, npos)
        else:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0: continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        npos = nr * 4 + nc
                        if grid[npos] == 0:
                            grid[npos] = nxt; dfs(nxt, npos); grid[npos] = 0
    dfs(1, val_to_pos[1])
    return sols

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = solve_hidato(pz["clues"])
        assert len(sols) == 1, f"{pz['name']} not unique: {len(sols)}"
        print(f"{pz['name']}: SOLUTIONS={len(sols)} SOL={sols[0]}")
