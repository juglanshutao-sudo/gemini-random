#!/usr/bin/env python3
"""Verify unique solutions for all 3 4x4 Arrow-Sudoku puzzles."""
import json

PUZZLES = [
  {
    "name": "入门：双箭求和",
    "arrows": [
      {
        "circle": 2,
        "shaft": [
          6,
          7
        ]
      },
      {
        "circle": 4,
        "shaft": [
          0,
          1
        ]
      },
      {
        "circle": 5,
        "shaft": [
          9,
          13
        ]
      },
      {
        "circle": 10,
        "shaft": [
          11,
          15
        ]
      }
    ],
    "givens": {
      "9": 1
    },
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
    "name": "进阶：交叉箭阵",
    "arrows": [
      {
        "circle": 2,
        "shaft": [
          6,
          7
        ]
      },
      {
        "circle": 4,
        "shaft": [
          0,
          1
        ]
      },
      {
        "circle": 10,
        "shaft": [
          11,
          15
        ]
      },
      {
        "circle": 13,
        "shaft": [
          9,
          8
        ]
      }
    ],
    "givens": {
      "0": 2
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
      1,
      2,
      4,
      3,
      4,
      3,
      2,
      1
    ]
  },
  {
    "name": "挑战：极简箭阵",
    "arrows": [
      {
        "circle": 2,
        "shaft": [
          6,
          10
        ]
      },
      {
        "circle": 4,
        "shaft": [
          0,
          1
        ]
      },
      {
        "circle": 9,
        "shaft": [
          13,
          12
        ]
      },
      {
        "circle": 14,
        "shaft": [
          15,
          11
        ]
      }
    ],
    "givens": {
      "0": 2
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
  }
]

def all_4x4_grids():
    grids = []
    def bt(g):
        if len(g) == 16: grids.append(tuple(g)); return
        idx = len(g); r, c = divmod(idx, 4)
        used = {g[r*4+j] for j in range(c)} | {g[i*4+c] for i in range(r)}
        br, bc = (r//2)*2, (c//2)*2
        for i in range(br, br+2):
            for j in range(bc, bc+2):
                p = i*4+j
                if p < idx: used.add(g[p])
        for v in (1,2,3,4):
            if v not in used: g.append(v); bt(g); g.pop()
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
            for arr in p["arrows"]:
                if g[arr["circle"]] != sum(g[i] for i in arr["shaft"]):
                    ok = False; break
            if ok: sols.append(list(g))
        assert len(sols) == 1, f"{p['name']} has {len(sols)} solutions"
        assert sols[0] == p["solution"]
        print(f"OK {p['name']}: unique solution verified (givens={len(givens)}, arrows={len(p['arrows'])})")
    print("ALL_ARROW_OK")

if __name__ == "__main__":
    main()
