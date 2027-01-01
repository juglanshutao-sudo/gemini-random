#!/usr/bin/env python3
"""Exhaustive 4x4 Hotaru Beam verifier: rays from numbered directed circles to target circles with exact 90-deg turns."""
DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

def find_paths(start, init_dir, turns_req, targets, blocked_starts):
    r0, c0 = divmod(start, 4)
    dr0, dc0 = DIRS[init_dir]
    nr, nc = r0 + dr0, c0 + dc0
    if not (0 <= nr < 4 and 0 <= nc < 4):
        return []
    nxt = nr * 4 + nc
    if nxt in targets:
        return [([start, nxt], nxt)] if turns_req == 0 else []
    if nxt in blocked_starts:
        return []
    results = []
    def dfs(cur, cur_dir, turns, path, visited):
        if turns > turns_req:
            return
        r, c = divmod(cur, 4)
        for dname, (dr, dc) in DIRS.items():
            if dr == -DIRS[cur_dir][0] and dc == -DIRS[cur_dir][1]:
                continue
            nt = turns + (0 if dname == cur_dir else 1)
            if nt > turns_req:
                continue
            nr2, nc2 = r + dr, c + dc
            if not (0 <= nr2 < 4 and 0 <= nc2 < 4):
                continue
            cell = nr2 * 4 + nc2
            if cell in visited:
                continue
            if cell in targets:
                if nt == turns_req:
                    results.append((path + [cell], cell))
                continue
            if cell in blocked_starts:
                continue
            dfs(cell, dname, nt, path + [cell], visited | {cell})
    dfs(nxt, init_dir, 0, [start, nxt], {start, nxt})
    return results

def solve_hotaru(circles):
    c_set = {c[0] for c in circles}
    cand = [find_paths(cell, d, t, c_set - {cell}, c_set) for cell, d, t in circles]
    sols = []
    def bt(idx, used_mid, used_tgt, chosen):
        if idx == len(circles):
            sols.append(list(chosen))
            return
        for path, tgt in cand[idx]:
            if tgt in used_tgt:
                continue
            mids = set(path[1:-1])
            if mids & used_mid:
                continue
            chosen.append(path)
            bt(idx + 1, used_mid | mids, used_tgt | {tgt}, chosen)
            chosen.pop()
    bt(0, set(), set(), [])
    return sols

PUZZLES = {
    "HB-1": [(1, "R", 1), (8, "U", 1), (9, "D", 2), (15, "L", 2)],
    "HB-2": [(1, "R", 0), (3, "D", 1), (9, "L", 2), (13, "U", 0)],
}

if __name__ == "__main__":
    for name, cs in PUZZLES.items():
        sols = solve_hotaru(cs)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} SOL={sols[0]}")
