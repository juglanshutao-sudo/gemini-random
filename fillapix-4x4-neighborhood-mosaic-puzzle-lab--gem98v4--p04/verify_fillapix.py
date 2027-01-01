#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P04 Fill-a-Pix 4x4 puzzles."""
PUZZLES = [
    ("FP-1", {(1, 1): 5, (1, 3): 3, (2, 0): 1, (2, 2): 6, (3, 2): 4, (3, 3): 4}),
    ("FP-2", {(0, 0): 2, (0, 1): 3, (0, 2): 3, (0, 3): 2, (1, 0): 3, (1, 1): 5, (1, 2): 5, (1, 3): 3, (2, 0): 3, (2, 1): 5, (2, 2): 5, (2, 3): 3, (3, 0): 2, (3, 1): 3, (3, 2): 3, (3, 3): 2}),
]

def solve(clues):
    sols = []
    for mask in range(1 << 16):
        ok = True
        for (r, c), target in clues.items():
            cnt = sum(
                1 for dr in (-1, 0, 1) for dc in (-1, 0, 1)
                if 0 <= r + dr < 4 and 0 <= c + dc < 4 and ((mask >> ((r + dr) * 4 + (c + dc))) & 1)
            )
            if cnt != target:
                ok = False; break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve(clues)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} FILLED={sols[0]}")
