#!/usr/bin/env python3
"""P03 Kurochute 4x4 Exhaustive 2^16 Unique-Solution Verifier (gem56b8)."""

PUZZLES = [
    ("KC-1", {(0, 0): 1, (0, 2): 1, (0, 3): 1, (1, 2): 1, (2, 0): 1, (3, 0): 3}),
    ("KC-2", {(0, 0): 1, (1, 1): 1, (1, 3): 2, (3, 0): 1, (3, 1): 3, (3, 2): 2}),
]


def solve(clues):
    sols = []
    clue_cells = set(clues.keys())
    for mask in range(1 << 16):
        if any((mask >> (r * 4 + c)) & 1 for r, c in clue_cells):
            continue
        ok = True
        for r in range(4):
            for c in range(4):
                if (mask >> (r * 4 + c)) & 1:
                    if c + 1 < 4 and ((mask >> (r * 4 + c + 1)) & 1):
                        ok = False; break
                    if r + 1 < 4 and ((mask >> ((r + 1) * 4 + c)) & 1):
                        ok = False; break
            if not ok:
                break
        if not ok:
            continue
        whites = [(r, c) for r in range(4) for c in range(4) if not ((mask >> (r * 4 + c)) & 1)]
        if not whites:
            continue
        vis = {whites[0]}
        stack = [whites[0]]
        while stack:
            r, c = stack.pop()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and not ((mask >> (nr * 4 + nc)) & 1) and (nr, nc) not in vis:
                    vis.add((nr, nc)); stack.append((nr, nc))
        if len(vis) != len(whites):
            continue
        for (r, c), d in clues.items():
            if not any(
                0 <= r + dr < 4 and 0 <= c + dc < 4 and ((mask >> ((r + dr) * 4 + (c + dc))) & 1)
                for dr, dc in ((-d, 0), (d, 0), (0, -d), (0, d))
            ):
                ok = False; break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols


if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve(clues)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
    print("KUROCHUTE 4x4 VERIFIER PASS")
