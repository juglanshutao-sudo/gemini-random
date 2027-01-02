#!/usr/bin/env python3
"""P03: Lighthouses 4x4 Exhaustive Unique-Solution Verifier (2^16 states)."""
import sys

def solve_lighthouses(clues: dict):
    """clues: {(r, c): count}. Ships cannot be placed on clues or 8-adjacent to any ship or clue."""
    sols = []
    clue_cells = set(clues.keys())
    for mask in range(1 << 16):
        ships = [(i // 4, i % 4) for i in range(16) if (mask >> i) & 1]
        if not ships:
            continue
        ship_set = set(ships)
        if ship_set & clue_cells:
            continue
        # No two ships 8-adjacent, and no ship 8-adjacent to any lighthouse
        ok = True
        for r, c in ships:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in ship_set or (nr, nc) in clue_cells:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        # Each lighthouse sees exact count of ships in its row + column
        for (lr, lc), target in clues.items():
            seen = sum(1 for sr, sc in ships if sr == lr or sc == lc)
            if seen != target:
                ok = False
                break
        if ok:
            sols.append(sorted(r * 4 + c for r, c in ships))
    return sols

PUZZLES = [
    ("LH-1", {(0, 0): 2, (2, 2): 2}),
    ("LH-2", {(0, 0): 1, (3, 2): 2}),
]

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_lighthouses(clues)
        print(f"{name}: SOLUTIONS={len(sols)} SHIPS={sols[0] if sols else []}")
        if len(sols) != 1:
            sys.exit(1)
