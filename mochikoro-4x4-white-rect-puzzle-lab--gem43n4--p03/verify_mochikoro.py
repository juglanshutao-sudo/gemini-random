PUZZLES = [
    ("MC-1", {(0,1):3, (1,0):1, (2,1):3, (3,0):1}, [[0,1,1,1],[1,0,0,0],[0,1,1,1],[1,0,0,0]]),
    ("MC-2", {(0,1):3, (1,0):2, (2,2):2, (3,1):1}, [[0,1,1,1],[1,0,0,0],[1,0,1,1],[0,1,0,0]]),
]

def is_valid(grid, clues):
    for (r, c), v in clues.items():
        if grid[r][c] == 0:
            return False
    for r in range(3):
        for c in range(3):
            if grid[r][c]==0 and grid[r+1][c]==0 and grid[r][c+1]==0 and grid[r+1][c+1]==0:
                return False
    vis = [[False]*4 for _ in range(4)]
    comps = []
    for r in range(4):
        for c in range(4):
            if grid[r][c] == 1 and not vis[r][c]:
                q = [(r, c)]; vis[r][c] = True; cells = []
                while q:
                    cr, cc = q.pop(); cells.append((cr, cc))
                    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                        nr, nc = cr+dr, cc+dc
                        if 0<=nr<4 and 0<=nc<4 and grid[nr][nc]==1 and not vis[nr][nc]:
                            vis[nr][nc] = True; q.append((nr, nc))
                rs = [p[0] for p in cells]; cs = [p[1] for p in cells]
                if len(cells) != (max(rs)-min(rs)+1)*(max(cs)-min(cs)+1):
                    return False
                for p in cells:
                    if p in clues and clues[p] != len(cells):
                        return False
                comps.append(cells)
    if not comps:
        return False
    seen = {0}; q = [0]
    while q:
        i = q.pop()
        for j in range(len(comps)):
            if j not in seen and any(abs(r1-r2)==1 and abs(c1-c2)==1 for r1,c1 in comps[i] for r2,c2 in comps[j]):
                seen.add(j); q.append(j)
    return len(seen) == len(comps)

for name, clues, expected in PUZZLES:
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
        if is_valid(g, clues):
            sols.append(g)
    assert len(sols) == 1 and sols[0] == expected, f"{name} failed: {len(sols)}"
    print(f"[PASS] {name}: SOLUTIONS=1 (exhaustive 2^16 verified)")
