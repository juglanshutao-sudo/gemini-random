#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for 4x4 Shugaku Corridor-Pillar Puzzle (P04, gem90m5)."""


def solve_shugaku(clues):
    pillar_map = {(r, c): k for r, c, k in clues}
    free = [(r, c) for r in range(4) for c in range(4) if (r, c) not in pillar_map]
    sols = []
    for mask in range(1 << len(free)):
        beds = {pos for i, pos in enumerate(free) if (mask >> i) & 1}
        corrs = {pos for i, pos in enumerate(free) if not ((mask >> i) & 1)}
        if not corrs or not beds:
            continue
        if any(
            all((r + dr, c + dc) in corrs for dr in (0, 1) for dc in (0, 1))
            for r in range(3)
            for c in range(3)
        ):
            continue
        start = next(iter(corrs))
        st, vis = [start], {start}
        while st:
            rr, cc = st.pop()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (rr + dr, cc + dc)
                if nb in corrs and nb not in vis:
                    vis.add(nb)
                    st.append(nb)
        if len(vis) != len(corrs):
            continue
        if not all(
            any((rr + dr, cc + dc) in corrs for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
            for rr, cc in beds
        ):
            continue
        if any(
            sum(1 for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)) if (pr + dr, pc + dc) in beds) != k
            for (pr, pc), k in pillar_map.items()
        ):
            continue
        sols.append(sorted(r * 4 + c for r, c in beds))
    return sols


PUZZLES = [
    {
        "id": "SG-1",
        "clues": [(0, 0, 2), (0, 3, 1), (1, 1, 2), (2, 3, 1), (3, 1, 1)],
        "expected": [1, 4, 7, 12],
    },
    {
        "id": "SG-2",
        "clues": [(0, 1, 1), (0, 3, 1), (2, 0, 1), (2, 2, 2), (3, 3, 2)],
        "expected": [2, 11, 12, 14],
    },
]

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_shugaku(p["clues"])
        assert len(sols) == 1, f"{p['id']} expected 1 solution, got {len(sols)}"
        assert sols[0] == p["expected"], f"{p['id']} mismatch: {sols[0]}"
        print(f"{p['id']} PASS: SOLUTIONS=1, beds={sols[0]}")
    print("SHUGAKU VERIFIER PASS (2/2 unique puzzles)")
