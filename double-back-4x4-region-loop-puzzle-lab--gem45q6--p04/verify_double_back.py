#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Batch 45 P04 Double Back 4x4 puzzles."""

PUZZLES = {
    "DB-1": [[0,0,1,1],[0,2,2,1],[0,2,3,1],[3,3,3,1]],
    "DB-2": [[0,0,0,1],[0,2,1,1],[2,2,3,1],[2,3,3,3]],
}

def all_ham_cycles_4x4():
    cycles = []
    vis = [[False]*4 for _ in range(4)]
    vis[0][0] = vis[0][1] = True
    path = [(0,0),(0,1)]
    def dfs(r, c):
        if len(path) == 16:
            if (r, c) == (1, 0):
                cycles.append(list(path))
            return
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4 and not vis[nr][nc]:
                vis[nr][nc] = True
                path.append((nr, nc))
                dfs(nr, nc)
                path.pop()
                vis[nr][nc] = False
    dfs(0, 1)
    return cycles

def count_solutions(regions):
    sols = []
    rids = {regions[r][c] for r in range(4) for c in range(4)}
    for path in all_ham_cycles_4x4():
        entries = {}
        for i in range(16):
            ra = regions[path[i][0]][path[i][1]]
            rb = regions[path[(i+1)%16][0]][path[(i+1)%16][1]]
            if ra != rb:
                entries[rb] = entries.get(rb, 0) + 1
        if all(entries.get(rid, 0) == 2 for rid in rids):
            sols.append(path)
    return sols

if __name__ == "__main__":
    for name, reg in PUZZLES.items():
        sols = count_solutions(reg)
        print(f"{name}: SOLUTIONS={len(sols)}")
        assert len(sols) == 1, f"{name} is not unique!"
    print("ALL DOUBLE BACK PUZZLES VERIFIED UNIQUE.")
