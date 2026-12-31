#!/usr/bin/env python3
"""P04 Tents & Trees 4x4 Exhaustive 2^16 Unique-Solution Verifier (gem56b8)."""

PUZZLES = [
    ("TT-1", [(0, 2), (1, 1), (1, 2), (3, 1)], [2, 0, 1, 1], [1, 1, 1, 1]),
    ("TT-2", [(0, 2), (2, 1), (2, 2), (2, 3)], [1, 1, 1, 1], [1, 1, 1, 1]),
]


def has_bipartite_match(trees, tents):
    if len(trees) != len(tents):
        return False
    adj = [[j for j, (xr, xc) in enumerate(tents) if abs(tr - xr) + abs(tc - xc) == 1] for tr, tc in trees]
    match_t = [-1] * len(tents)
    def dfs(u, vis):
        for v in adj[u]:
            if vis[v]: continue
            vis[v] = True
            if match_t[v] == -1 or dfs(match_t[v], vis):
                match_t[v] = u
                return True
        return False
    return all(dfs(u, [False] * len(tents)) for u in range(len(trees)))


def solve(trees, row_counts, col_counts):
    tree_set = set(trees)
    sols = []
    total = sum(row_counts)
    for mask in range(1 << 16):
        if mask.bit_count() != total:
            continue
        tents, rc, cc = [], [0] * 4, [0] * 4
        ok = True
        for i in range(16):
            if (mask >> i) & 1:
                r, c = divmod(i, 4)
                if (r, c) in tree_set:
                    ok = False; break
                rc[r] += 1; cc[c] += 1
                tents.append((r, c))
        if not ok or rc != row_counts or cc != col_counts:
            continue
        for a in range(len(tents)):
            for b in range(a + 1, len(tents)):
                if abs(tents[a][0] - tents[b][0]) <= 1 and abs(tents[a][1] - tents[b][1]) <= 1:
                    ok = False; break
            if not ok:
                break
        if ok and has_bipartite_match(trees, tents):
            sols.append([r * 4 + c for r, c in tents])
    return sols


if __name__ == "__main__":
    for name, trees, rc, cc in PUZZLES:
        sols = solve(trees, rc, cc)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} TENTS={sols[0]}")
    print("TENTS & TREES 4x4 VERIFIER PASS")
