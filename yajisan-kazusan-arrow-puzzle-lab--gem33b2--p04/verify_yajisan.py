#!/usr/bin/env python3
DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
PUZZLES = [
    {"name": "Level 1 (4x4)", "clues": {(2, 0): ("U", 1), (1, 3): ("L", 2), (3, 3): ("L", 2), (0, 2): ("L", 0), (2, 2): ("L", 0), (0, 1): ("R", 1), (3, 2): ("L", 2)}},
    {"name": "Level 2 (4x4)", "clues": {(2, 2): ("D", 1), (2, 1): ("L", 0), (2, 0): ("D", 1), (2, 3): ("D", 0), (1, 3): ("L", 2), (0, 0): ("R", 1), (0, 3): ("L", 2)}},
]

def solve_yajisan(clues):
    sols = []
    for mask in range(1 << 16):
        shaded = {(i // 4, i % 4) for i in range(16) if (mask >> i) & 1}
        if any((r+1, c) in shaded or (r, c+1) in shaded for r, c in shaded):
            continue
        unsh = [(r, c) for r in range(4) for c in range(4) if (r, c) not in shaded]
        if not unsh: continue
        vis = {unsh[0]}; q = [unsh[0]]
        while q:
            r, c = q.pop()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nb = (r+dr, c+dc)
                if 0 <= nb[0] < 4 and 0 <= nb[1] < 4 and nb not in shaded and nb not in vis:
                    vis.add(nb); q.append(nb)
        if len(vis) != len(unsh): continue
        ok = True
        for (r, c), (d, val) in clues.items():
            if (r, c) in shaded: continue
            dr, dc = DIRS[d]; cnt = 0; nr, nc = r+dr, c+dc
            while 0 <= nr < 4 and 0 <= nc < 4:
                if (nr, nc) in shaded: cnt += 1
                nr += dr; nc += dc
            if cnt != val: ok = False; break
        if ok: sols.append(sorted(shaded))
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_yajisan(p["clues"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        print(f"YAJISAN {p['name']}: SOLUTIONS=1 VERIFIED -> {sols[0]}")
