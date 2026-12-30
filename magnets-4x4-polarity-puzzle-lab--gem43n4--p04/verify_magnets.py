PUZZLES = [
    ("MG-1",
     [((0,0),(0,1)),((0,2),(1,2)),((0,3),(1,3)),((1,0),(2,0)),((1,1),(2,1)),((2,2),(2,3)),((3,0),(3,1)),((3,2),(3,3))],
     [2,2,0,1], [2,1,1,1], [1,1,1,2], [0,2,2,1],
     [[1,-1,1,-1],[0,1,-1,1],[0,-1,0,0],[0,0,-1,1]]),
    ("MG-2",
     [((0,0),(1,0)),((0,1),(0,2)),((0,3),(1,3)),((1,1),(1,2)),((2,0),(2,1)),((2,2),(3,2)),((2,3),(3,3)),((3,0),(3,1))],
     [0,1,1,2], [1,0,1,2], [2,0,1,1], [1,1,1,1],
     [[-1,0,0,0],[1,0,0,0],[0,0,-1,1],[1,-1,1,-1]]),
]

def solve(doms, rp, rn, cp, cn):
    sols = []
    g = [[0]*4 for _ in range(4)]
    def bt(idx):
        if idx == len(doms):
            for r in range(4):
                if sum(1 for c in range(4) if g[r][c]==1) != rp[r]: return
                if sum(1 for c in range(4) if g[r][c]==-1) != rn[r]: return
            for c in range(4):
                if sum(1 for r in range(4) if g[r][c]==1) != cp[c]: return
                if sum(1 for r in range(4) if g[r][c]==-1) != cn[c]: return
            sols.append([row[:] for row in g])
            return
        (r1,c1),(r2,c2) = doms[idx]
        for v1, v2 in [(0,0),(1,-1),(-1,1)]:
            ok = True
            for r, c, v in [(r1,c1,v1),(r2,c2,v2)]:
                if v != 0:
                    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                        nr, nc = r+dr, c+dc
                        if 0<=nr<4 and 0<=nc<4 and g[nr][nc]==v:
                            ok = False; break
                if not ok: break
            if ok:
                g[r1][c1], g[r2][c2] = v1, v2
                bt(idx+1)
                g[r1][c1] = g[r2][c2] = 0
    bt(0)
    return sols

for name, doms, rp, rn, cp, cn, expected in PUZZLES:
    sols = solve(doms, rp, rn, cp, cn)
    assert len(sols) == 1 and sols[0] == expected, f"{name} failed: {len(sols)}"
    print(f"[PASS] {name}: SOLUTIONS=1 (exhaustive 3^8 verified)")
