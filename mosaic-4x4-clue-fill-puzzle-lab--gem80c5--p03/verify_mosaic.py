#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Mosaic (Fill-a-Pix) 4x4 puzzles."""

PUZZLES = [
    {"id": "MS-1", "clues": {(1, 1): 6, (1, 2): 5, (1, 3): 4, (2, 1): 5, (2, 2): 6, (3, 1): 3, (3, 2): 3, (3, 3): 2}},
    {"id": "MS-2", "clues": {(1, 1): 4, (1, 2): 5, (1, 3): 3, (2, 1): 5, (2, 2): 4, (2, 3): 3, (3, 1): 3, (3, 2): 3, (3, 3): 2}},
]

def solve_mosaic(clues):
    sols = []
    for mask in range(1 << 16):
        ok = True
        for (r, c), target in clues.items():
            cnt = 0
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < 4 and 0 <= nc < 4 and ((mask >> (nr * 4 + nc)) & 1):
                        cnt += 1
            if cnt != target:
                ok = False
                break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_mosaic(p["clues"])
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        print(f"{p['id']}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
