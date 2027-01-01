#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Fill-a-Pix 4x4 puzzles (Batch 82 P03)."""

PUZZLES = [
    {
        "name": "Diagonal Ribbon",
        "clues": {(0, 1): 4, (0, 2): 2, (0, 3): 1, (1, 0): 4, (1, 2): 4, (2, 0): 2, (2, 2): 5, (3, 1): 2},
        "solution": [
            [1, 1, 0, 0],
            [1, 0, 1, 0],
            [0, 1, 0, 1],
            [0, 0, 1, 1],
        ],
    },
    {
        "name": "Bridge Arch",
        "clues": {(0, 0): 3, (0, 2): 4, (0, 3): 2, (1, 1): 6, (1, 2): 6, (1, 3): 4, (2, 0): 4, (2, 1): 5, (2, 2): 5, (3, 0): 2, (3, 3): 2},
        "solution": [
            [0, 1, 1, 0],
            [1, 1, 0, 1],
            [1, 0, 1, 1],
            [0, 1, 0, 0],
        ],
    },
]


def neighbors(r: int, c: int):
    return [(nr, nc) for nr in range(max(0, r - 1), min(4, r + 2))
            for nc in range(max(0, c - 1), min(4, c + 2))]


def count_3x3(mask: int, r: int, c: int) -> int:
    return sum((mask >> (nr * 4 + nc)) & 1 for nr, nc in neighbors(r, c))


def solve_fillapix(clues: dict) -> list:
    sols = []
    for mask in range(1 << 16):
        if all(count_3x3(mask, r, c) == v for (r, c), v in clues.items()):
            sols.append(mask)
    return sols


def grid_to_mask(grid) -> int:
    mask = 0
    for r in range(4):
        for c in range(4):
            if grid[r][c]:
                mask |= (1 << (r * 4 + c))
    return mask


def main():
    for idx, p in enumerate(PUZZLES, 1):
        sols = solve_fillapix(p["clues"])
        expected = grid_to_mask(p["solution"])
        assert len(sols) == 1, f"Puzzle {idx} ({p['name']}) has {len(sols)} solutions"
        assert sols[0] == expected, f"Puzzle {idx} solution mismatch"
        print(f"PASS P03-{idx} ({p['name']}): clues={len(p['clues'])}, unique_solutions=1")


if __name__ == "__main__":
    main()
