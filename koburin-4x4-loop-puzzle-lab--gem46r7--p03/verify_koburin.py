#!/usr/bin/env python3
"""Backtracking unique-solution verifier for Koburin 4x4 puzzles."""

N = 4
PUZZLES = {
    "KOB-1": {(1, 0): 1, (2, 2): 1},
    "KOB-2": {(0, 1): 2, (1, 0): 2},
}

def nbrs(r, c):
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < N and 0 <= nc < N:
            yield (nr, nc)

def has_ham_cycle(cells):
    k = len(cells)
    if k < 4 or k % 2 == 1:
        return []
    cset = set(cells)
    adj = {u: [v for v in nbrs(*u) if v in cset] for u in cells}
    if any(len(adj[u]) < 2 for u in cells):
        return []
    start = min(cells)
    cycles = []
    path = [start]
    visited = {start}
    def bt(u):
        if len(path) == k:
            if start in adj[u] and path[1] < path[-1]:
                cycles.append(list(path))
            return
        for v in adj[u]:
            if v not in visited:
                visited.add(v); path.append(v); bt(v); path.pop(); visited.remove(v)
    bt(start)
    return cycles

def solve_koburin(clues):
    free = [(r, c) for r in range(N) for c in range(N) if (r, c) not in clues]
    sols = []
    def search_blacks(idx, blacks):
        if idx == len(free):
            for (r, c), val in clues.items():
                if sum(1 for nb in nbrs(r, c) if nb in blacks) != val:
                    return
            loop_cells = [u for u in free if u not in blacks]
            for cyc in has_ham_cycle(loop_cells):
                sols.append((sorted(blacks), cyc))
            return
        u = free[idx]
        search_blacks(idx + 1, blacks)
        if all(nb not in blacks for nb in nbrs(*u)):
            blacks.add(u)
            ok = all(sum(1 for x in nbrs(*nb) if x in blacks) <= clues[nb] for nb in nbrs(*u) if nb in clues)
            if ok:
                search_blacks(idx + 1, blacks)
            blacks.remove(u)
    search_blacks(0, set())
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve_koburin(clues)
        assert len(sols) == 1, f"{name} must have unique solution, got {len(sols)}!"
        print(f"{name}: SOLUTIONS={len(sols)} blacks={sols[0][0]} loop_len={len(sols[0][1])}")
    print("ALL KOBURIN PUZZLES VERIFIED UNIQUE.")
