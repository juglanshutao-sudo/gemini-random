#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for 4x4 Pentopia-style Arrow-Sighting Nearest-Black puzzles."""

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

def check_mask(mask, clues):
    black = {i for i in range(16) if (mask >> i) & 1}
    if not black or (black & set(clues.keys())):
        return False
    for i in black:
        r, c = divmod(i, 4)
        if c + 1 < 4 and (i + 1) in black: return False
        if r + 1 < 4 and (i + 4) in black: return False
    for pos, req_dirs in clues.items():
        r, c = divmod(pos, 4)
        best_d, best_set = 99, set()
        for dname, (dr, dc) in DIRS.items():
            for step in range(1, 4):
                nr, nc = r + dr * step, c + dc * step
                if not (0 <= nr < 4 and 0 <= nc < 4): break
                if (nr * 4 + nc) in black:
                    if step < best_d: best_d, best_set = step, {dname}
                    elif step == best_d: best_set.add(dname)
                    break
        if best_set != set(req_dirs):
            return False
    return True

def solve(clues):
    return [m for m in range(1 << 16) if check_mask(m, clues)]

PUZZLES = [
    {"name": "PT-1", "clues": {0: "R", 2: "DL", 4: "D", 5: "RU", 10: "U", 12: "U", 14: "R"}},
    {"name": "PT-2", "clues": {0: "D", 1: "R", 5: "DL", 6: "U", 10: "L", 11: "D", 13: "U"}},
]

if __name__ == "__main__":
    for pz in PUZZLES:
        sols = solve(pz["clues"])
        assert len(sols) == 1, f"{pz['name']} not unique: {len(sols)}"
        b = [i for i in range(16) if (sols[0] >> i) & 1]
        print(f"{pz['name']}: SOLUTIONS={len(sols)} BLACK={b}")
