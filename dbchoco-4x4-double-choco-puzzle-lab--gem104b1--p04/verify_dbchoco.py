#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Double Choco 4x4 (Batch 104 P04)."""

def canonical_shape(cells):
    forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = []
                for r, c in cells:
                    x, y = (c, r) if swap else (r, c)
                    pts.append((x * sx, y * sy))
                mr = min(p[0] for p in pts)
                mc = min(p[1] for p in pts)
                forms.append(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return min(forms)

def is_connected(cells):
    if not cells:
        return False
    s = set(cells)
    q = [next(iter(s))]
    vis = {q[0]}
    while q:
        r, c = q.pop()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (r + dr, c + dc)
            if nb in s and nb not in vis:
                vis.add(nb)
                q.append(nb)
    return len(vis) == len(s)

PUZZLES = [
    {
        "id": "DC-1",
        "regions": [
            0, 0, 0, 0,
            0, 0, 0, 0,
            1, 1, 1, 1,
            1, 1, 1, 1,
        ],
        "givens": {1: 0, 5: 0, 9: 1, 13: 1},
    },
    {
        "id": "DC-2",
        "regions": [
            0, 0, 1, 1,
            0, 0, 1, 1,
            2, 2, 3, 3,
            2, 2, 3, 3,
        ],
        "givens": {4: 1, 5: 0, 6: 1, 7: 0, 10: 1, 12: 1, 13: 0, 14: 1},
    },
]

def solve(p):
    regs = p["regions"]
    givens = p["givens"]
    reg_ids = sorted(set(regs))
    reg_cells = {rid: [divmod(i, 4) for i, r in enumerate(regs) if r == rid] for rid in reg_ids}
    sols = []
    for mask in range(1 << 16):
        ok = True
        for idx, val in givens.items():
            if ((mask >> idx) & 1) != val:
                ok = False
                break
        if not ok:
            continue
        for rid in reg_ids:
            cells = reg_cells[rid]
            b = [rc for rc in cells if (mask >> (rc[0] * 4 + rc[1])) & 1]
            w = [rc for rc in cells if not ((mask >> (rc[0] * 4 + rc[1])) & 1)]
            if len(b) != len(w) or not is_connected(b) or not is_connected(w):
                ok = False
                break
            if canonical_shape(b) != canonical_shape(w):
                ok = False
                break
        if ok:
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

def main():
    for p in PUZZLES:
        sols = solve(p)
        print(f"{p['id']}: SOLUTIONS={len(sols)} BLACK={sols[0] if sols else None}")
        assert len(sols) == 1, f"{p['id']} not unique: {len(sols)}"

if __name__ == "__main__":
    main()
