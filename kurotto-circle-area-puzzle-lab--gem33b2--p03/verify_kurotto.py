#!/usr/bin/env python3
PUZZLES = [
    {"name": "Level 1 (4x4)", "clues": {(2, 2): 3, (0, 1): 2, (2, 0): 3, (1, 2): 1, (1, 3): 1}},
    {"name": "Level 2 (4x4)", "clues": {(3, 1): 4, (1, 1): 5, (2, 2): 7, (2, 1): 2, (1, 3): 5}},
]

def solve_kurotto(clues):
    cells = [(r, c) for r in range(4) for c in range(4) if (r, c) not in clues]
    sols = []
    for mask in range(1 << len(cells)):
        shaded = {cells[i] for i in range(len(cells)) if (mask >> i) & 1}
        comp_id, comp_sz, cid = {}, {}, 0
        for cell in shaded:
            if cell in comp_id: continue
            q = [cell]; comp_id[cell] = cid; sz = 0
            while q:
                r, c = q.pop(); sz += 1
                for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                    nb = (r+dr, c+dc)
                    if nb in shaded and nb not in comp_id:
                        comp_id[nb] = cid; q.append(nb)
            comp_sz[cid] = sz; cid += 1
        ok = True
        for (r, c), req in clues.items():
            adj = {comp_id[(r+dr, c+dc)] for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if (r+dr, c+dc) in comp_id}
            if sum(comp_sz[k] for k in adj) != req:
                ok = False; break
        if ok:
            sols.append(sorted(shaded))
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_kurotto(p["clues"])
        assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
        print(f"KUROTTO {p['name']}: SOLUTIONS=1 VERIFIED -> {sols[0]}")
