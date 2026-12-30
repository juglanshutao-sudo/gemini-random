def is_single_loop(loop_cells):
    if len(loop_cells) < 4 or len(loop_cells) % 2 == 1:
        return False
    cell_set = set(loop_cells)
    adj = {u: [] for u in loop_cells}
    for r, c in loop_cells:
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            v = (r + dr, c + dc)
            if v in cell_set:
                adj[(r, c)].append(v)
    if any(len(adj[u]) < 2 for u in loop_cells):
        return False
    start = loop_cells[0]
    visited = {start}
    def dfs(u, depth):
        if depth == len(loop_cells):
            return start in adj[u]
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                if dfs(v, depth + 1):
                    return True
                visited.remove(v)
        return False
    return dfs(start, 1)

def solve_yajilin(clues, N=4):
    free_cells = [(r, c) for r in range(N) for c in range(N) if (r, c) not in clues]
    sols = []
    def enum_black(idx, blacks):
        if idx == len(free_cells):
            for (cr, cc), (dr, dc, cnt) in clues.items():
                got = 0
                nr, nc = cr + dr, cc + dc
                while 0 <= nr < N and 0 <= nc < N:
                    if (nr, nc) in blacks:
                        got += 1
                    nr += dr
                    nc += dc
                if got != cnt:
                    return
            loop_cells = [u for u in free_cells if u not in blacks]
            if is_single_loop(loop_cells):
                sols.append(sorted(blacks))
            return
        u = free_cells[idx]
        enum_black(idx + 1, blacks)
        r, c = u
        if all((r + dr, c + dc) not in blacks for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]):
            blacks.add(u)
            enum_black(idx + 1, blacks)
            blacks.remove(u)
    enum_black(0, set())
    return sols

PUZZLES = {
    "YJ-1": {(0, 1): (1, 0, 0), (0, 3): (1, 0, 0), (2, 1): (-1, 0, 0)},
    "YJ-2": {(0, 1): (1, 0, 1), (0, 2): (1, 0, 0), (2, 2): (-1, 0, 0)},
}

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve_yajilin(clues)
        print(f"{name}: SOLUTIONS={len(sols)} -> blacks={sols[0]}")
        assert len(sols) == 1, f"{name} must have unique solution!"
