#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Double Choco puzzles."""
from collections import deque

def canonical_shape(cells):
    forms = []
    for sx in (1, -1):
        for sy in (1, -1):
            for swap in (False, True):
                pts = [(c * sx, r * sy) if swap else (r * sx, c * sy) for r, c in cells]
                mr, mc = min(p[0] for p in pts), min(p[1] for p in pts)
                forms.append(tuple(sorted((p[0] - mr, p[1] - mc) for p in pts)))
    return min(forms)

def is_connected(cells):
    if not cells:
        return False
    s = set(cells)
    q = deque([next(iter(s))])
    vis = {q[0]}
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (r + dr, c + dc)
            if nb in s and nb not in vis:
                vis.add(nb); q.append(nb)
    return len(vis) == len(s)

def solve_double_choco(gray_mask, clues):
    valid_regions = []
    for mask in range(1, 1 << 16):
        bits = [i for i in range(16) if (mask >> i) & 1]
        if len(bits) % 2 != 0:
            continue
        k = len(bits) // 2
        g_cells = [(i // 4, i % 4) for i in bits if (gray_mask >> i) & 1]
        w_cells = [(i // 4, i % 4) for i in bits if not ((gray_mask >> i) & 1)]
        if len(g_cells) != k or len(w_cells) != k:
            continue
        if any(i in clues and clues[i] != k for i in bits):
            continue
        if not is_connected([(i // 4, i % 4) for i in bits]):
            continue
        if not is_connected(g_cells) or not is_connected(w_cells):
            continue
        if canonical_shape(g_cells) != canonical_shape(w_cells):
            continue
        valid_regions.append(mask)

    by_lowest = {i: [] for i in range(16)}
    for m in valid_regions:
        by_lowest[(m & -m).bit_length() - 1].append(m)

    sols = []
    def dfs(used, chosen):
        if used == 0xFFFF:
            sols.append(tuple(sorted(chosen)))
            return
        rem = (~used) & 0xFFFF
        first = (rem & -rem).bit_length() - 1
        for m in by_lowest[first]:
            if (m & used) == 0:
                dfs(used | m, chosen + [m])
    dfs(0, [])
    return sols

def make_mask(idxs):
    m = 0
    for i in idxs:
        m |= (1 << i)
    return m

PUZZLES = [
    ("DC-1", make_mask([0, 4, 2, 3, 8, 12, 13, 11]), {0: 2, 2: 2, 8: 3, 11: 1, 14: 3, 5: 2}),
    ("DC-2", make_mask([0, 1, 2, 7, 8, 9, 10, 15]), {0: 3, 7: 1, 8: 3, 15: 1, 5: 3, 12: 3}),
]

if __name__ == "__main__":
    for name, gm, clues in PUZZLES:
        sols = solve_double_choco(gm, clues)
        print(f"{name}: SOLUTIONS={len(sols)} REGIONS={[bin(x).count('1') for x in sols[0]] if sols else []}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("DOUBLE CHOCO VERIFIER PASS")
