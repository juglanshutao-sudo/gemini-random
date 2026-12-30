#!/usr/bin/env python3
"""Exhaustive 2^16 unique-solution verifier for 4x4 Yin-Yang puzzles."""
from collections import deque

def is_valid(bits):
    g = [[(bits >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
    for r in range(3):
        for c in range(3):
            s = g[r][c] + g[r][c+1] + g[r+1][c] + g[r+1][c+1]
            if s == 0 or s == 4:
                return False
    for col in (0, 1):
        cells = [(r, c) for r in range(4) for c in range(4) if g[r][c] == col]
        if not cells:
            return False
        vis = {cells[0]}
        q = deque([cells[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0<=nr<4 and 0<=nc<4 and g[nr][nc]==col and (nr,nc) not in vis:
                    vis.add((nr,nc)); q.append((nr,nc))
        if len(vis) != len(cells):
            return False
    return True

PUZZLES = [
    ("YinYang-1", {(0,3):0,(1,0):0,(2,2):1,(3,0):1,(3,2):1,(3,3):0},
     [[0,0,0,0],[0,1,1,0],[0,0,1,0],[1,1,1,0]]),
    ("YinYang-2", {(0,3):0,(1,0):0,(1,2):1,(1,3):1,(3,0):1,(3,1):1},
     [[0,0,0,0],[0,1,1,1],[0,0,0,1],[1,1,1,1]]),
]

if __name__ == "__main__":
    valid = [b for b in range(1 << 16) if is_valid(b)]
    for name, clues, expected in PUZZLES:
        matches = [b for b in valid if all(((b >> (r*4 + c)) & 1) == v for (r, c), v in clues.items())]
        assert len(matches) == 1, f"{name}: expected 1 solution, got {len(matches)}"
        sol = [[(matches[0] >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
        assert sol == expected, f"{name}: solution mismatch"
        print(f"[PASS] {name}: unique Yin-Yang solution verified (2^16 exhaustive)")
