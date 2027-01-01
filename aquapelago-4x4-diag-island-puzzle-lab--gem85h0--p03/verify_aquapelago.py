#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P03 Aquapelago 4x4 puzzles."""
from collections import deque

PUZZLES = [
    ("AQ-1", {0: 3, 3: 1, 5: 3}),
    ("AQ-2", {0: 1, 3: 3, 6: 3}),
]

def check_board(sh, clues):
    for k, v in clues.items():
        if not sh[k]: return False
    for r in range(4):
        for c in range(4):
            i = r * 4 + c
            if sh[i]:
                if c + 1 < 4 and sh[i + 1]: return False
                if r + 1 < 4 and sh[i + 4]: return False
    for r in range(3):
        for c in range(3):
            if not sh[r*4+c] and not sh[r*4+c+1] and not sh[(r+1)*4+c] and not sh[(r+1)*4+c+1]:
                return False
    whites = [i for i in range(16) if not sh[i]]
    if not whites: return False
    vis = {whites[0]}; q = deque([whites[0]])
    while q:
        u = q.popleft(); r, c = divmod(u, 4)
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr*4+nc
                if not sh[v] and v not in vis: vis.add(v); q.append(v)
    if len(vis) != len(whites): return False
    dsize = [0]*16; dvis = set()
    for i in range(16):
        if sh[i] and i not in dvis:
            comp = []; q = deque([i]); dvis.add(i)
            while q:
                u = q.popleft(); comp.append(u); r, c = divmod(u, 4)
                for dr, dc in ((-1,-1),(-1,1),(1,-1),(1,1)):
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr*4+nc
                        if sh[v] and v not in dvis: dvis.add(v); q.append(v)
            for u in comp: dsize[u] = len(comp)
    return all(dsize[k] == v for k, v in clues.items())

def main():
    for name, clues in PUZZLES:
        sols = []
        for mask in range(1 << 16):
            sh = [(mask >> i) & 1 for i in range(16)]
            if check_board(sh, clues):
                sols.append([i for i in range(16) if sh[i]])
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} SHADED={sols[0]}")

if __name__ == "__main__":
    main()
