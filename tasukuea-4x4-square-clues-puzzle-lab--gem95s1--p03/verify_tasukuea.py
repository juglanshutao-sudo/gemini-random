#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for Tasukuea 4x4 puzzles."""
from collections import deque

PUZZLES = [
  {
    "name": "Puzzle 1",
    "clues": {
      "2,1": 5,
      "2,2": 1,
      "0,3": 0
    },
    "solution_mask": 10291
  },
  {
    "name": "Puzzle 2",
    "clues": {
      "0,1": 1,
      "3,1": 1,
      "2,1": 4
    },
    "solution_mask": 7361
  }
]

def is_valid(mask, clues):
    for (r, c) in clues:
        if (mask >> (r*4+c)) & 1:
            return False
    whites = [(r, c) for r in range(4) for c in range(4) if not ((mask >> (r*4+c)) & 1)]
    if not whites:
        return False
    vis = {whites[0]}
    q = deque([whites[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4 and not ((mask >> (nr*4+nc)) & 1) and (nr, nc) not in vis:
                vis.add((nr, nc)); q.append((nr, nc))
    if len(vis) != len(whites):
        return False
    b_vis = set(); cell_to_comp = {}; comp_area = {}; cid = 0
    for r in range(4):
        for c in range(4):
            if ((mask >> (r*4+c)) & 1) and (r, c) not in b_vis:
                comp = []; q = deque([(r, c)]); b_vis.add((r, c))
                while q:
                    cr, cc = q.popleft(); comp.append((cr, cc))
                    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                        nr, nc = cr+dr, cc+dc
                        if 0 <= nr < 4 and 0 <= nc < 4 and ((mask >> (nr*4+nc)) & 1) and (nr, nc) not in b_vis:
                            b_vis.add((nr, nc)); q.append((nr, nc))
                rs = [p[0] for p in comp]; cs = [p[1] for p in comp]
                h = max(rs)-min(rs)+1; w = max(cs)-min(cs)+1
                if h != w or len(comp) != h*w:
                    return False
                comp_area[cid] = len(comp)
                for p in comp: cell_to_comp[p] = cid
                cid += 1
    for (r, c), target in clues.items():
        adj = set()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            if (r+dr, c+dc) in cell_to_comp:
                adj.add(cell_to_comp[(r+dr, c+dc)])
        if sum(comp_area[i] for i in adj) != target:
            return False
    return True

def main():
    for p in PUZZLES:
        clues = {tuple(map(int, k.split(","))): v for k, v in p["clues"].items()}
        sols = [m for m in range(1 << 16) if is_valid(m, clues)]
        print(f"{p['name']}: SOLUTIONS={len(sols)}, expected={p['solution_mask']}, found={sols}")
        assert len(sols) == 1 and sols[0] == p["solution_mask"]
    print("TASUKUEA_4X4_VERIFIED: ALL_PUZZLES_UNIQUE_SOLUTIONS=1")

if __name__ == "__main__":
    main()
