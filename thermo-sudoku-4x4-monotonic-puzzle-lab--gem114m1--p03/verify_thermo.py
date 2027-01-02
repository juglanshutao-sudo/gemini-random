#!/usr/bin/env python3
"""Verify unique solutions for all 3 4x4 Thermo-Sudoku puzzles."""
import json

PUZZLES = [
  {
    "name": "入门：单调温标",
    "thermos": [
      [
        0,
        1,
        2,
        3
      ],
      [
        6,
        7,
        11,
        10
      ],
      [
        9,
        8,
        4,
        5
      ],
      [
        15,
        14,
        13,
        12
      ]
    ],
    "givens": {},
    "solution": [
      1,
      2,
      3,
      4,
      3,
      4,
      1,
      2,
      2,
      1,
      4,
      3,
      4,
      3,
      2,
      1
    ]
  },
  {
    "name": "进阶：折线温标",
    "thermos": [
      [
        1,
        0,
        4,
        8
      ],
      [
        6,
        10,
        9,
        5
      ],
      [
        11,
        7,
        3
      ],
      [
        12,
        13,
        14
      ]
    ],
    "givens": {
      "2": 3
    },
    "solution": [
      2,
      1,
      3,
      4,
      3,
      4,
      1,
      2,
      4,
      3,
      2,
      1,
      1,
      2,
      4,
      3
    ]
  },
  {
    "name": "挑战：零线索温标",
    "thermos": [
      [
        2,
        6,
        7
      ],
      [
        5,
        4,
        0,
        1
      ],
      [
        11,
        10,
        9,
        8
      ],
      [
        12,
        13,
        14
      ]
    ],
    "givens": {},
    "solution": [
      3,
      4,
      1,
      2,
      2,
      1,
      3,
      4,
      4,
      3,
      2,
      1,
      1,
      2,
      4,
      3
    ]
  }
]

def all_4x4_grids():
    grids = []
    def bt(g):
        if len(g) == 16:
            grids.append(tuple(g)); return
        idx = len(g); r, c = divmod(idx, 4)
        used = {g[r*4+j] for j in range(c)} | {g[i*4+c] for i in range(r)}
        br, bc = (r//2)*2, (c//2)*2
        for i in range(br, br+2):
            for j in range(bc, bc+2):
                p = i*4+j
                if p < idx: used.add(g[p])
        for v in (1,2,3,4):
            if v not in used:
                g.append(v); bt(g); g.pop()
    bt([])
    return grids

def main():
    grids = all_4x4_grids()
    assert len(grids) == 288
    for p in PUZZLES:
        givens = {int(k): v for k, v in p["givens"].items()}
        sols = []
        for g in grids:
            if any(g[k] != v for k, v in givens.items()): continue
            ok = True
            for th in p["thermos"]:
                for a, b in zip(th, th[1:]):
                    r1, c1 = divmod(a, 4); r2, c2 = divmod(b, 4)
                    assert abs(r1-r2) + abs(c1-c2) == 1, "Non-orthogonal thermo"
                    if not (g[a] < g[b]): ok = False; break
                if not ok: break
            if ok: sols.append(list(g))
        assert len(sols) == 1, f"{p['name']} has {len(sols)} solutions"
        assert sols[0] == p["solution"]
        print(f"OK {p['name']}: unique solution verified (givens={len(givens)}, thermos={len(p['thermos'])})")
    print("ALL_THERMO_OK")

if __name__ == "__main__":
    main()
