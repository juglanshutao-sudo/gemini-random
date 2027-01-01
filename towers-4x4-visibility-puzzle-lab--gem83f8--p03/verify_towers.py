#!/usr/bin/env python3
"""Exact backtracking solver and uniqueness verifier for Towers 4x4 Visibility Puzzle Lab."""
import itertools

PUZZLES = [
  {
    "name": "Level 1 \u2014 Skyline Classic",
    "top": [
      4,
      2,
      2,
      1
    ],
    "bottom": [
      1,
      2,
      3,
      3
    ],
    "left": [
      4,
      2,
      2,
      1
    ],
    "right": [
      1,
      2,
      3,
      3
    ],
    "solution": [
      [
        1,
        2,
        3,
        4
      ],
      [
        2,
        1,
        4,
        3
      ],
      [
        3,
        4,
        2,
        1
      ],
      [
        4,
        3,
        1,
        2
      ]
    ]
  },
  {
    "name": "Level 2 \u2014 Twin Ridges",
    "top": [
      2,
      3,
      2,
      1
    ],
    "bottom": [
      1,
      2,
      3,
      3
    ],
    "left": [
      2,
      3,
      2,
      1
    ],
    "right": [
      1,
      2,
      3,
      3
    ],
    "solution": [
      [
        3,
        1,
        2,
        4
      ],
      [
        1,
        2,
        4,
        3
      ],
      [
        2,
        4,
        3,
        1
      ],
      [
        4,
        3,
        1,
        2
      ]
    ]
  }
]

def visible_count(seq):
    mx, cnt = 0, 0
    for v in seq:
        if v > mx:
            mx = v
            cnt += 1
    return cnt

def solve_towers(top, bottom, left, right):
    perms = list(itertools.permutations([1, 2, 3, 4]))
    row_cands = [[p for p in perms if visible_count(p) == left[r] and visible_count(p[::-1]) == right[r]] for r in range(4)]
    sols = []
    for r0 in row_cands[0]:
        for r1 in row_cands[1]:
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in row_cands[2]:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                if r3 not in row_cands[3]: continue
                g = (r0, r1, r2, r3)
                if all(visible_count([g[r][c] for r in range(4)]) == top[c] and visible_count([g[r][c] for r in range(3,-1,-1)]) == bottom[c] for c in range(4)):
                    sols.append([list(row) for row in g])
    return sols

def self_test():
    for p in PUZZLES:
        sols = solve_towers(p["top"], p["bottom"], p["left"], p["right"])
        assert len(sols) == 1, f"{p['name']} expected 1 unique solution, got {len(sols)}"
        assert sols[0] == p["solution"], f"{p['name']} solution mismatch"
    print(f"OK: verified {len(PUZZLES)} unique-solution 4x4 Towers puzzles.")

if __name__ == "__main__":
    self_test()
