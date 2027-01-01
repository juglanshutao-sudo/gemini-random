#!/usr/bin/env python3
"""Exact solver and uniqueness verifier for Unequal (Futoshiki) 4x4 Puzzle Lab."""
import itertools

PUZZLES = [
  {
    "name": "Level 1 \u2014 Monotone Cascade",
    "givens": [
      [
        0,
        0,
        1
      ]
    ],
    "ineqs": [
      [
        2,
        2,
        2,
        3,
        ">"
      ],
      [
        3,
        0,
        3,
        1,
        ">"
      ],
      [
        3,
        1,
        3,
        2,
        ">"
      ],
      [
        3,
        2,
        3,
        3,
        ">"
      ],
      [
        1,
        3,
        2,
        3,
        "<"
      ]
    ],
    "solution": [
      [
        1,
        2,
        3,
        4
      ],
      [
        3,
        4,
        1,
        2
      ],
      [
        2,
        1,
        4,
        3
      ],
      [
        4,
        3,
        2,
        1
      ]
    ]
  },
  {
    "name": "Level 2 \u2014 Crossed Ridges",
    "givens": [
      [
        0,
        0,
        2
      ]
    ],
    "ineqs": [
      [
        0,
        2,
        1,
        2,
        "<"
      ],
      [
        1,
        1,
        2,
        1,
        "<"
      ],
      [
        1,
        2,
        2,
        2,
        ">"
      ],
      [
        2,
        1,
        3,
        1,
        "<"
      ],
      [
        2,
        2,
        3,
        2,
        ">"
      ],
      [
        2,
        3,
        3,
        3,
        ">"
      ]
    ],
    "solution": [
      [
        2,
        4,
        1,
        3
      ],
      [
        3,
        1,
        4,
        2
      ],
      [
        1,
        2,
        3,
        4
      ],
      [
        4,
        3,
        2,
        1
      ]
    ]
  }
]

def solve_unequal(givens, ineqs):
    perms = list(itertools.permutations([1, 2, 3, 4]))
    sols = []
    for r0 in perms:
        for r1 in perms:
            if any(r0[c] == r1[c] for c in range(4)): continue
            for r2 in perms:
                if any(r2[c] in (r0[c], r1[c]) for c in range(4)): continue
                r3 = tuple(10 - r0[c] - r1[c] - r2[c] for c in range(4))
                g = (r0, r1, r2, r3)
                if any(g[r][c] != v for r, c, v in givens): continue
                ok = True
                for r1i, c1i, r2i, c2i, op in ineqs:
                    if op == "<" and not (g[r1i][c1i] < g[r2i][c2i]): ok = False; break
                    if op == ">" and not (g[r1i][c1i] > g[r2i][c2i]): ok = False; break
                if ok:
                    sols.append([list(row) for row in g])
    return sols

def self_test():
    for p in PUZZLES:
        sols = solve_unequal(p["givens"], p["ineqs"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["solution"], f"{p['name']} mismatch"
    print(f"OK: verified {len(PUZZLES)} unique-solution 4x4 Unequal puzzles.")

if __name__ == "__main__":
    self_test()
