#!/usr/bin/env python3
"""P04: Entry-Exit 4x4 Hamiltonian Region-Loop Verifier (Batch 110 / gem110h7)."""

PUZZLES = {
    "EE-1": [4, 0, 0, 3, 4, 3, 3, 3, 2, 3, 3, 1, 2, 2, 1, 1],
    "EE-2": [0, 0, 0, 0, 0, 0, 1, 1, 3, 4, 1, 1, 2, 2, 1, 1],
}

def all_ham_cycles_4x4():
    adj = [[] for _ in range(16)]
    for i in range(16):
        r, c = divmod(i, 4)
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                adj[i].append(nr*4+nc)
    cycles = set()
    path = [0]; vis = 1
    def dfs(u):
        nonlocal vis
        if len(path) == 16:
            if 0 in adj[u]:
                c1 = tuple(path); c2 = tuple([0] + list(reversed(path[1:])))
                cycles.add(min(c1, c2))
            return
        for v in adj[u]:
            if not (vis & (1 << v)):
                vis |= (1 << v); path.append(v); dfs(v); path.pop(); vis &= ~(1 << v)
    dfs(0)
    return sorted(cycles)

def satisfies_entry_exit(cycle, regions):
    trans = sum(1 for i in range(16) if regions[cycle[i]] != regions[cycle[(i + 1) % 16]])
    return trans == len(set(regions))

if __name__ == "__main__":
    cycles = all_ham_cycles_4x4()
    for name, regs in PUZZLES.items():
        sols = [c for c in cycles if satisfies_entry_exit(c, regs)]
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} CYCLE={list(sols[0])}")
