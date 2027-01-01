#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for P04 Pipelink 4x4 (Hamiltonian single loop with pre-placed pipe tiles)."""
# Tile types: 'H'(L-R), 'V'(U-D), 'DR'(D-R), 'DL'(D-L), 'UR'(U-R), 'UL'(U-L)
# On a 4x4 grid without crossings (pure Hamiltonian cycle), each cell has degree 2!
# Enumerate all Hamiltonian cycles on 4x4 grid (known count = 6 undirected cycles).

DIRS = [(-1, 0, "U", "D"), (1, 0, "D", "U"), (0, -1, "L", "R"), (0, 1, "R", "L")]
PAIR_TO_TILE = {
    frozenset(("L", "R")): "H",
    frozenset(("U", "D")): "V",
    frozenset(("D", "R")): "DR",
    frozenset(("D", "L")): "DL",
    frozenset(("U", "R")): "UR",
    frozenset(("U", "L")): "UL",
}

def all_ham_cycles_4x4():
    # Start at (0,0), force first step right (0,1) to avoid reversal duplicates
    cycles = []
    visited = [False] * 16
    path = [0]
    visited[0] = True

    def dfs(u):
        if len(path) == 16:
            r, c = divmod(u, 4)
            if (r, c) in {(1, 0), (0, 1)}:
                # Build tile map
                tiles = [""] * 16
                for idx in range(16):
                    cur = path[idx]
                    prv = path[(idx - 1) % 16]
                    nxt = path[(idx + 1) % 16]
                    cr, cc = divmod(cur, 4)
                    dirs = set()
                    for nb in (prv, nxt):
                        nr, nc = divmod(nb, 4)
                        if nr == cr - 1: dirs.add("U")
                        elif nr == cr + 1: dirs.add("D")
                        elif nc == cc - 1: dirs.add("L")
                        elif nc == cc + 1: dirs.add("R")
                    tiles[cur] = PAIR_TO_TILE[frozenset(dirs)]
                cycles.append(tiles)
            return
        r, c = divmod(u, 4)
        for dr, dc, _, _ in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr * 4 + nc
                if not visited[v]:
                    if len(path) == 1 and v != 1:
                        continue  # break symmetry: 0 -> 1
                    visited[v] = True
                    path.append(v)
                    dfs(v)
                    path.pop()
                    visited[v] = False

    dfs(0)
    return cycles

ALL_CYCLES = all_ham_cycles_4x4()
PUZZLES = [
    {"name": "PL-1", "clues": {5: "H", 6: "DL", 9: "H", 10: "UL"}},
    {"name": "PL-2", "clues": {5: "V", 6: "V", 9: "UR", 10: "UL"}},
]

if __name__ == "__main__":
    print(f"TOTAL_4x4_HAM_CYCLES={len(ALL_CYCLES)}")
    for idx, cyc in enumerate(ALL_CYCLES):
        print(f"  cycle[{idx}]: center5,6,9,10={[cyc[5], cyc[6], cyc[9], cyc[10]]}")
    for p in PUZZLES:
        sols = [c for c in ALL_CYCLES if all(c[k] == v for k, v in p["clues"].items())]
        print(f"{p['name']}: SOLUTIONS={len(sols)} TILES={sols[0] if sols else None}")
        assert len(sols) == 1
