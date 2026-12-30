#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Shingoki 4x4 vertex-grid puzzles."""
import sys

PUZZLES = [
    (
        "Puzzle 1",
        {(1,1):('W',2), (2,0):('B',2), (2,3):('B',3), (3,2):('B',3)},
        [[0,1,1],[0,0,0],[1,0,1],[1,1,0]],
        [[0,1,0,1],[0,1,0,1],[1,0,1,0]],
    ),
    (
        "Puzzle 2",
        {(0,3):('B',4), (1,1):('B',2), (2,3):('B',3), (3,1):('W',2)},
        [[0,1,1],[1,0,0],[0,0,1],[1,1,0]],
        [[0,1,0,1],[1,0,0,1],[1,0,1,0]],
    ),
]

def solve(clues, limit=2):
    H = [[0]*3 for _ in range(4)]
    V = [[0]*4 for _ in range(3)]
    deg = [[0]*4 for _ in range(4)]
    edges = [('H', r, c) for r in range(4) for c in range(3)] + [('V', r, c) for r in range(3) for c in range(4)]
    rem = [[0]*4 for _ in range(4)]
    for t, r, c in edges:
        if t == 'H': rem[r][c] += 1; rem[r][c+1] += 1
        else: rem[r][c] += 1; rem[r+1][c] += 1
    sols = []

    def check():
        verts = [(r, c) for r in range(4) for c in range(4) if deg[r][c] > 0]
        if not verts or any(deg[r][c] != 2 for r, c in verts): return False
        seen = {verts[0]}; st = [verts[0]]
        while st:
            r, c = st.pop()
            for nb in ([(r,c-1)] if c>0 and H[r][c-1] else []) + ([(r,c+1)] if c<3 and H[r][c] else []) + ([(r-1,c)] if r>0 and V[r-1][c] else []) + ([(r+1,c)] if r<3 and V[r][c] else []):
                if nb not in seen: seen.add(nb); st.append(nb)
        if len(seen) != len(verts): return False
        for (r, c), (col, tgt) in clues.items():
            if deg[r][c] != 2: return False
            hl, hr = (c>0 and H[r][c-1]==1), (c<3 and H[r][c]==1)
            hu, hd = (r>0 and V[r-1][c]==1), (r<3 and V[r][c]==1)
            straight = (hl and hr) or (hu and hd)
            if (col == 'W') != straight: return False
            arms = 0
            if hl:
                cc = c
                while cc > 0 and H[r][cc-1]: arms += 1; cc -= 1
            if hr:
                cc = c
                while cc < 3 and H[r][cc]: arms += 1; cc += 1
            if hu:
                rr = r
                while rr > 0 and V[rr-1][c]: arms += 1; rr -= 1
            if hd:
                rr = r
                while rr < 3 and V[rr][c]: arms += 1; rr += 1
            if arms != tgt: return False
        return True

    def bt(idx):
        if len(sols) >= limit: return
        if idx == len(edges):
            if check(): sols.append(([r[:] for r in H], [r[:] for r in V]))
            return
        t, r, c = edges[idx]
        u = (r, c); v = (r, c+1) if t == 'H' else (r+1, c)
        rem[u[0]][u[1]] -= 1; rem[v[0]][v[1]] -= 1
        for val in (0, 1):
            if val == 1:
                if deg[u[0]][u[1]] >= 2 or deg[v[0]][v[1]] >= 2: continue
                deg[u[0]][u[1]] += 1; deg[v[0]][v[1]] += 1
                if t == 'H': H[r][c] = 1
                else: V[r][c] = 1
            ok = True
            for w in (u, v):
                dw, rw = deg[w[0]][w[1]], rem[w[0]][w[1]]
                if dw == 1 and rw == 0: ok = False; break
                if w in clues and dw + rw < 2: ok = False; break
            if ok: bt(idx + 1)
            if val == 1:
                deg[u[0]][u[1]] -= 1; deg[v[0]][v[1]] -= 1
                if t == 'H': H[r][c] = 0
                else: V[r][c] = 0
        rem[u[0]][u[1]] += 1; rem[v[0]][v[1]] += 1

    bt(0)
    return sols

if __name__ == "__main__":
    for name, cl, eH, eV in PUZZLES:
        sols = solve(cl, limit=2)
        assert len(sols) == 1 and sols[0] == (eH, eV), f"{name}: got {len(sols)}"
        print(f"[PASS] Shingoki {name}: SOLUTIONS=1, matches embedded solution")
    sys.exit(0)
