#!/usr/bin/env python3
"""Exhaustive verifier for Mejilink 4x4 Vertex Tile-Loop Puzzle Lab (Batch 99 P04)."""

PUZZLES = [
    {
        "name": "Puzzle 1 — Four-Tile Perimeter Loop",
        "dotted": [
            ((0,0),(0,1)), ((0,0),(1,0)), ((0,1),(0,2)), ((0,1),(1,1)),
            ((0,2),(0,3)), ((0,2),(1,2)), ((0,3),(1,3)), ((1,0),(1,1)),
            ((1,0),(2,0)), ((1,1),(2,1)), ((1,2),(2,2)), ((1,3),(2,3)),
            ((2,0),(2,1)), ((2,0),(3,0)), ((2,2),(3,2)), ((2,3),(3,3)),
            ((3,0),(3,1)), ((3,1),(3,2)), ((3,2),(3,3)),
        ],
    },
    {
        "name": "Puzzle 2 — Asymmetric Core Loop",
        "dotted": [
            ((0,0),(0,1)), ((0,0),(1,0)), ((0,1),(0,2)), ((0,2),(0,3)),
            ((0,2),(1,2)), ((0,3),(1,3)), ((1,0),(1,1)), ((1,0),(2,0)),
            ((1,1),(1,2)), ((1,1),(2,1)), ((1,2),(1,3)), ((2,0),(2,1)),
            ((2,0),(3,0)), ((2,2),(3,2)), ((2,3),(3,3)), ((3,0),(3,1)),
            ((3,2),(3,3)),
        ],
    },
]

def enumerate_simple_cycles():
    verts = [(r, c) for r in range(4) for c in range(4)]
    edges = [((r, c), (r, c + 1)) for r in range(4) for c in range(3)] + \
            [((r, c), (r + 1, c)) for r in range(3) for c in range(4)]
    adj = {v: [] for v in verts}
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    cycles, seen = [], set()
    for start in verts:
        def dfs(cur, path, vis):
            for nb in adj[cur]:
                if nb == start and len(path) >= 4:
                    es = frozenset(tuple(sorted((path[i], path[(i + 1) % len(path)]))) for i in range(len(path)))
                    if es not in seen:
                        seen.add(es)
                        cycles.append(es)
                elif nb > start and nb not in vis:
                    vis.add(nb)
                    path.append(nb)
                    dfs(nb, path, vis)
                    path.pop()
                    vis.remove(nb)
        dfs(start, [start], {start})
    return cycles

def cell_edges(r, c):
    return [((r,c),(r,c+1)), ((r+1,c),(r+1,c+1)), ((r,c),(r+1,c)), ((r,c+1),(r+1,c+1))]

def get_tiles(dotted_set):
    vis, tiles = set(), []
    for r in range(3):
        for c in range(3):
            if (r, c) in vis:
                continue
            comp, q = [], [(r, c)]
            vis.add((r, c))
            while q:
                cr, cc = q.pop()
                comp.append((cr, cc))
                for dr, dc, edge in [
                    (-1, 0, ((cr, cc), (cr, cc + 1))),
                    (1, 0, ((cr + 1, cc), (cr + 1, cc + 1))),
                    (0, -1, ((cr, cc), (cr + 1, cc))),
                    (0, 1, ((cr, cc + 1), (cr + 1, cc + 1))),
                ]:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < 3 and 0 <= nc < 3 and (nr, nc) not in vis and edge not in dotted_set:
                        vis.add((nr, nc))
                        q.append((nr, nc))
            perim = {e for cr, cc in comp for e in cell_edges(cr, cc) if e in dotted_set}
            tiles.append((comp, perim))
    return tiles

def main():
    cycles = enumerate_simple_cycles()
    print(f"TOTAL_4x4_VERTEX_SIMPLE_CYCLES={len(cycles)}")
    assert len(cycles) == 213
    for p in PUZZLES:
        dset = frozenset(p["dotted"])
        tiles = get_tiles(dset)
        sols = [c for c in cycles if c.issubset(dset) and all(len(perim - c) == len(comp) for comp, perim in tiles)]
        print(f"{p['name']}: SOLUTIONS={len(sols)}, tiles={len(tiles)}, areas={[len(t[0]) for t in tiles]}, loop_len={len(sols[0]) if sols else 0}")
        assert len(sols) == 1
    print("ALL_MEJILINK_VERIFIED_PASS")

if __name__ == "__main__":
    main()
