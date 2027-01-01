#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Shirokuro (White-Black Link) 4x4 puzzles."""
# Rule: Every white circle (W) connects to a distinct black circle (B) via a straight
# horizontal or vertical segment that does not pass through any other circle or cross/overlap
# any other segment.
PUZZLES = {
    "SK-1": [
        "B...",
        "W..W",
        "B.W.",
        ".BWB",
    ],
    "SK-2": [
        "B..B",
        "W...",
        "BW.W",
        "B.W.",
    ],
}

def solve_shirokuro(grid):
    whites, blacks, circles = [], [], set()
    for r in range(4):
        for c in range(4):
            ch = grid[r][c]
            if ch == "W":
                whites.append((r, c)); circles.add((r, c))
            elif ch == "B":
                blacks.append((r, c)); circles.add((r, c))
    assert len(whites) == len(blacks)
    cands = []
    for wr, wc in whites:
        opts = []
        for br, bc in blacks:
            if wr == br:
                step = 1 if bc > wc else -1
                path = [(wr, x) for x in range(wc + step, bc, step)]
                if not any(p in circles for p in path):
                    opts.append(((wr, wc), (br, bc), set(path) | {(wr, wc), (br, bc)}))
            elif wc == bc:
                step = 1 if br > wr else -1
                path = [(x, wc) for x in range(wr + step, br, step)]
                if not any(p in circles for p in path):
                    opts.append(((wr, wc), (br, bc), set(path) | {(wr, wc), (br, bc)}))
        cands.append(opts)

    sols = []
    def dfs(idx, used_cells, chosen):
        if idx == len(whites):
            sols.append(list(chosen))
            return
        for w, b, cells in cands[idx]:
            if cells.isdisjoint(used_cells):
                chosen.append((w, b))
                dfs(idx + 1, used_cells | cells, chosen)
                chosen.pop()
    dfs(0, set(), [])
    return sols

if __name__ == "__main__":
    for name, g in PUZZLES.items():
        sols = solve_shirokuro(g)
        print(f"{name}: SOLUTIONS={len(sols)} PAIRS={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
