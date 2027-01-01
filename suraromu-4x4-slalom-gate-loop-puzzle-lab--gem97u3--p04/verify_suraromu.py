#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Suraromu (Slalom) 4x4 gate-order loop puzzles."""
# Grid 4x4: start cell S, walls '#', gates {cell: (num, dir)} where dir='H' means loop enters/exits horizontally
# (passing through a vertical gate line) and 'V' means loop enters/exits vertically.
# Rule: Simple orthogonal closed loop starting & ending at S, avoiding '#', visiting every empty/gate cell at most once,
# passing through gates 1..K in exact ascending order (or reverse, since a loop has 2 orientations -> canonicalize by
# requiring gate 1 visited before gate K) with all cells of the board except '#' visited (full-board slalom) OR
# let's specify exact Suraromu rule: simple loop through all gates 1..K in order, plus visited cells = non-wall cells
# (Wait: standard Suraromu allows unvisited empty cells, so to guarantee unique 4x4 solution with walls + gates,
# let's verify exact simple loops on 4x4!).
PUZZLES = {
    "SL-1": {
        "start": (0, 0),
        "walls": {(1, 1), (2, 2)},
        # Gates: cell -> (order_idx, orientation 'H' or 'V')
        "gates": {(0, 2): (1, "H"), (2, 3): (2, "V"), (3, 1): (3, "H"), (2, 0): (4, "V")},
    },
    "SL-2": {
        "start": (0, 0),
        "walls": {(1, 2), (2, 1)},
        "gates": {(0, 1): (1, "H"), (1, 3): (2, "V"), (3, 2): (3, "H"), (1, 0): (4, "V")},
    },
}

def solve_suraromu(puz):
    start = puz["start"]
    walls = puz["walls"]
    gates = puz["gates"]
    k = len(gates)
    sols = set()

    def dfs(r, c, visited, path, gate_seq):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < 4 and 0 <= nc < 4) or (nr, nc) in walls:
                continue
            if (nr, nc) == start and len(path) >= 4:
                # Check gate sequence matches 1..k or k..1
                if gate_seq == list(range(1, k + 1)) or gate_seq == list(range(k, 0, -1)):
                    # Check gate entry/exit orientations
                    full = path + [start]
                    ok = True
                    for idx in range(1, len(path)):
                        cell = path[idx]
                        if cell in gates:
                            _, ori = gates[cell]
                            pr, pc = full[idx - 1]
                            xr, xc = full[idx + 1]
                            if ori == "H" and not (pr == cell[0] == xr):
                                ok = False; break
                            if ori == "V" and not (pc == cell[1] == xc):
                                ok = False; break
                    if ok:
                        # Canonical undirected edge set
                        edges = frozenset(tuple(sorted((full[i], full[i + 1]))) for i in range(len(path)))
                        sols.add(edges)
                continue
            if (nr, nc) in visited:
                continue
            nseq = gate_seq + ([gates[(nr, nc)][0]] if (nr, nc) in gates else [])
            # Prune non-monotonic gate order
            if len(nseq) >= 2:
                inc = all(nseq[i] == i + 1 for i in range(len(nseq)))
                dec = all(nseq[i] == k - i for i in range(len(nseq)))
                if not (inc or dec):
                    continue
            dfs(nr, nc, visited | {(nr, nc)}, path + [(nr, nc)], nseq)

    dfs(start[0], start[1], {start}, [start], [])
    return list(sols)

if __name__ == "__main__":
    for name, p in PUZZLES.items():
        sols = solve_suraromu(p)
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} EDGES={len(sols[0]) if sols else 0}")
