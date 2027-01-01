#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Tawa 4x4 Pyramid-Black puzzles."""

PUZZLES = [
    {"id": "TW-1", "clues": {0: 1, 5: 2, 10: 1, 14: 2}},
    {"id": "TW-2", "clues": {2: 1, 5: 2, 8: 1, 15: 1}},
]


def solve(clues):
    sols = []
    for mask in range(1 << 16):
        ok = True
        for c in clues:
            if (mask >> c) & 1:
                ok = False; break
        if not ok:
            continue
        for r in range(3):
            for c in range(4):
                idx = r * 4 + c
                if ((mask >> idx) & 1) and not ((mask >> ((r + 1) * 4 + c)) & 1):
                    ok = False; break
            if not ok:
                break
        if not ok:
            continue
        for idx, target in clues.items():
            r, c = divmod(idx, 4)
            cnt = sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=r+dr<4 and 0<=c+dc<4 and ((mask >> ((r+dr)*4+c+dc)) & 1))
            if cnt != target:
                ok = False; break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols


if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve(p["clues"])
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        print(f"{p['id']}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
