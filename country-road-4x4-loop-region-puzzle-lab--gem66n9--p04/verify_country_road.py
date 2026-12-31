#!/usr/bin/env python3
"""P04: Country Road 4x4 Exhaustive Unique-Solution Verifier"""
PUZZLES = {
    "CR-1": {
        "regions": [[0, 0, 1, 1], [0, 2, 2, 1], [3, 2, 4, 4], [3, 3, 4, 4]],
        "clues": {0: 3, 1: 3, 2: 2, 3: 1, 4: 3},
    },
    "CR-2": {
        "regions": [[0, 0, 0, 1], [2, 2, 0, 1], [2, 3, 3, 1], [2, 3, 4, 4]],
        "clues": {0: 4, 1: 2, 2: 3, 3: 3, 4: 2},
    },
}
EDGES = []
for r in range(4):
    for c in range(4):
        if c + 1 < 4: EDGES.append(((r, c), (r, c + 1)))
        if r + 1 < 4: EDGES.append(((r, c), (r + 1, c)))

def solve_country_road(regions, clues):
    adj_all = {(r, c): [] for r in range(4) for c in range(4)}
    for u, v in EDGES:
        adj_all[u].append(v); adj_all[v].append(u)
    num_regions = len({regions[r][c] for r in range(4) for c in range(4)})
    cycles, sols = set(), []
    def check_cycle(path):
        visited = set(path)
        for u, v in EDGES:
            if u not in visited and v not in visited and regions[u[0]][u[1]] != regions[v[0]][v[1]]:
                return False
        reg_seq = [regions[r][c] for r, c in path]
        rot = next((i for i in range(len(reg_seq)) if reg_seq[i] != reg_seq[i - 1]), 0)
        seq = reg_seq[rot:] + reg_seq[:rot]
        runs = []
        for x in seq:
            if not runs or runs[-1][0] != x: runs.append([x, 1])
            else: runs[-1][1] += 1
        seen_regs = [r for r, _ in runs]
        if len(seen_regs) != num_regions or len(set(seen_regs)) != num_regions:
            return False
        counts = dict(runs)
        return all(counts.get(rid, 0) == req for rid, req in clues.items())
    for start in [(r, c) for r in range(4) for c in range(4)]:
        def dfs(cur, path, used):
            for nxt in adj_all[cur]:
                if nxt == start and len(path) >= 4:
                    rev = [path[0]] + list(reversed(path[1:]))
                    canon = min(tuple(path), tuple(rev))
                    if canon not in cycles:
                        cycles.add(canon)
                        if check_cycle(list(canon)): sols.append(list(canon))
                elif nxt > start and nxt not in used:
                    used.add(nxt); path.append(nxt); dfs(nxt, path, used); path.pop(); used.remove(nxt)
        dfs(start, [start], {start})
    return sols

if __name__ == "__main__":
    for name, p in PUZZLES.items():
        sols = solve_country_road(p["regions"], p["clues"])
        print(f"{name}: SOLUTIONS={len(sols)} CYCLE={sols[0]}")
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
    print("COUNTRY ROAD VERIFIER PASS")
