#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Yosenabe (straight orthogonal non-crossing slides into connected pots)."""

def is_connected(cells):
    if not cells:
        return False
    seen = set()
    stack = [next(iter(cells))]
    while stack:
        r, c = stack.pop()
        if (r, c) in seen:
            continue
        seen.add((r, c))
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            if (r+dr, c+dc) in cells and (r+dr, c+dc) not in seen:
                stack.append((r+dr, c+dc))
    return len(seen) == len(cells)

def solve_yosenabe(ingredients, pots):
    pot_of = {}
    for pi, (_, cells) in enumerate(pots):
        assert is_connected(cells), f"Pot {pi} is not orthogonally connected"
        for cell in cells:
            pot_of[cell] = pi
    ing_set = {(r, c) for r, c, _ in ingredients}
    sols = []

    def paths_for(r, c):
        cands = []
        if (r, c) in pot_of:
            cands.append([(r, c)])
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            path = [(r, c)]
            nr, nc = r + dr, c + dc
            while 0 <= nr < 4 and 0 <= nc < 4:
                if (nr, nc) in ing_set:
                    break
                path.append((nr, nc))
                if (nr, nc) in pot_of:
                    cands.append(list(path))
                nr += dr; nc += dc
        return cands

    all_cands = [paths_for(r, c) for r, c, _ in ingredients]
    used = set()
    pot_sums = [0] * len(pots)
    chosen = []

    def dfs(idx):
        if idx == len(ingredients):
            if all(pot_sums[i] == pots[i][0] for i in range(len(pots))):
                sols.append([p[-1] for p in chosen])
            return
        val = ingredients[idx][2]
        for path in all_cands[idx]:
            if any(cell in used for cell in path):
                continue
            pi = pot_of[path[-1]]
            if pot_sums[pi] + val > pots[pi][0]:
                continue
            for cell in path: used.add(cell)
            pot_sums[pi] += val
            chosen.append(path)
            dfs(idx + 1)
            chosen.pop()
            pot_sums[pi] -= val
            for cell in path: used.remove(cell)

    dfs(0)
    return sols

PUZZLES = [
    {
        "name": "YN-1",
        "ingredients": [(0, 0, 3), (0, 3, 2), (2, 1, 4), (3, 2, 5)],
        "pots": [(7, {(1, 0), (1, 1)}), (7, {(2, 2), (2, 3)})],
    },
    {
        "name": "YN-2",
        "ingredients": [(0, 1, 2), (1, 3, 6), (2, 0, 5), (3, 2, 4)],
        "pots": [(8, {(0, 2), (1, 2)}), (9, {(2, 1), (2, 2)})],
    },
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_yosenabe(p["ingredients"], p["pots"])
        print(f"{p['name']}: SOLUTIONS={len(sols)} DESTS={sols[0] if sols else None}")
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
