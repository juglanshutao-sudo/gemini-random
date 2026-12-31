#!/usr/bin/env python3
"""P03: Four Winds (Eminent Domain) 4x4 Exhaustive Unique-Solution Verifier"""
PUZZLES = {
    "FW-1": {(1, 1): 2, (1, 2): 1, (1, 3): 2, (3, 0): 3, (3, 2): 3},
    "FW-2": {(0, 0): 4, (0, 3): 3, (1, 1): 1, (2, 1): 2, (3, 2): 1},
}

def solve_four_winds(clues):
    clue_list = sorted(clues.items())
    clue_set = set(clues.keys())
    sols = []
    def dfs(idx, used, assign):
        if idx == len(clue_list):
            if len(used) + len(clue_set) == 16:
                sols.append(dict(assign))
            return
        (cr, cc), val = clue_list[idx]
        rays, max_len = [], []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            cells = []
            r, c = cr + dr, cc + dc
            while 0 <= r < 4 and 0 <= c < 4 and (r, c) not in clue_set and (r, c) not in used:
                cells.append((r, c)); r += dr; c += dc
            rays.append(cells); max_len.append(len(cells))
        if sum(max_len) < val:
            return
        for u in range(min(val, max_len[0]) + 1):
            for dn in range(min(val - u, max_len[1]) + 1):
                for lf in range(min(val - u - dn, max_len[2]) + 1):
                    rt = val - u - dn - lf
                    if rt <= max_len[3]:
                        added = rays[0][:u] + rays[1][:dn] + rays[2][:lf] + rays[3][:rt]
                        used.update(added)
                        assign[(cr, cc)] = (u, dn, lf, rt)
                        dfs(idx + 1, used, assign)
                        del assign[(cr, cc)]
                        used.difference_update(added)
    dfs(0, set(), {})
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve_four_winds(clues)
        print(f"{name}: SOLUTIONS={len(sols)} ASSIGN={sols[0]}")
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
    print("FOUR WINDS VERIFIER PASS")
