#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P04 Dominion 4x4 puzzles."""
from collections import deque

PUZZLES = [
    ("DM-1", {0: 'A', 1: 'A', 6: 'B', 7: 'B', 8: 'C', 15: 'C'}),
    ("DM-2", {0: 'A', 4: 'A', 2: 'B', 7: 'B', 9: 'C', 15: 'C'}),
]

def check_board(sh, clues):
    if any(sh[k] for k in clues): return False
    vis = set(); n_dom = 0
    for i in range(16):
        if sh[i] and i not in vis:
            comp = []; q = deque([i]); vis.add(i)
            while q:
                u = q.popleft(); comp.append(u); r, c = divmod(u, 4)
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr*4+nc
                        if sh[v] and v not in vis: vis.add(v); q.append(v)
            if len(comp) != 2: return False
            n_dom += 1
    if n_dom < 2: return False
    reg = [-1]*16; rid = 0
    for i in range(16):
        if not sh[i] and reg[i] == -1:
            q = deque([i]); reg[i] = rid
            while q:
                u = q.popleft(); r, c = divmod(u, 4)
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < 4 and 0 <= nc < 4:
                        v = nr*4+nc
                        if not sh[v] and reg[v] == -1: reg[v] = rid; q.append(v)
            rid += 1
    by_let = {}
    for k, ch in clues.items():
        by_let.setdefault(ch, set()).add(reg[k])
    if any(len(v) != 1 for v in by_let.values()): return False
    rids = [next(iter(v)) for v in by_let.values()]
    return len(set(rids)) == len(rids)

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
