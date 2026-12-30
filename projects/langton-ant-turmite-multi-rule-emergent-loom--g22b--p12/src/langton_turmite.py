"""Multi-color Langton's Ant & 2D Turmite Emergent Loom V2."""

def simulate_langton(rule: str = "RL", steps: int = 500) -> dict:
    if not rule or any(c not in "LR" for c in rule):
        raise ValueError("Rule must be non-empty string of L/R")
    if steps < 0:
        raise ValueError("steps must be >= 0")
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    x = y = d = 0
    grid: dict[tuple[int, int], int] = {}
    k = len(rule)
    for _ in range(steps):
        c = grid.get((x, y), 0)
        turn = 1 if rule[c] == "R" else -1
        d = (d + turn) % 4
        grid[(x, y)] = (c + 1) % k
        x += dirs[d][0]; y += dirs[d][1]
    return {"pos": (x, y), "dir": d, "nonzero_cells": sum(1 for v in grid.values() if v != 0), "steps": steps}

def simulate_turmite(table: dict, steps: int = 500) -> dict:
    """General 2D Turmite: table[(state, color)] = (write_color, turn_delta, next_state)."""
    if steps < 0:
        raise ValueError("steps must be >= 0")
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    x = y = d = state = 0
    grid: dict[tuple[int, int], int] = {}
    for _ in range(steps):
        c = grid.get((x, y), 0)
        wc, turn, nstate = table[(state, c)]
        grid[(x, y)] = wc
        d = (d + turn) % 4
        state = nstate
        x += dirs[d][0]; y += dirs[d][1]
    return {"pos": (x, y), "state": state, "nonzero_cells": sum(1 for v in grid.values() if v != 0), "steps": steps}
