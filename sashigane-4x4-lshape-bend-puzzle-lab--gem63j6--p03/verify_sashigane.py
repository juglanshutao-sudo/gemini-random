#!/usr/bin/env python3
"""Exact backtracking verifier for 4x4 Sashigane (L-shape bend partition) puzzles."""
from __future__ import annotations
import json
import sys


def generate_l_shapes(n: int) -> list[dict]:
    """Generate all valid L-shapes (1-cell-wide bend with two orthogonal arms >=1 cell)."""
    shapes = []
    for br in range(n):
        for bc in range(n):
            for vdir in (-1, 1):
                for hdir in (-1, 1):
                    # vertical arm length >= 1, horizontal arm length >= 1
                    vr = br + vdir
                    v_arm = []
                    while 0 <= vr < n:
                        v_arm.append((vr, bc))
                        hc = bc + hdir
                        h_arm = []
                        while 0 <= hc < n:
                            h_arm.append((br, hc))
                            cells = frozenset([(br, bc)] + v_arm + h_arm)
                            v_end = v_arm[-1]
                            h_end = h_arm[-1]
                            # Arrow at end points toward the bend
                            v_arrow = "U" if vdir == 1 else "D"
                            h_arrow = "L" if hdir == 1 else "R"
                            shapes.append({
                                "bend": (br, bc),
                                "cells": cells,
                                "size": len(cells),
                                "ends": {v_end: v_arrow, h_end: h_arrow},
                            })
                            hc += hdir
                        vr += vdir
    return shapes


def solve_sashigane(n: int, bends: dict[tuple[int, int], int], arrows: dict[tuple[int, int], str]) -> list[list[dict]]:
    all_shapes = generate_l_shapes(n)
    valid_shapes = []
    for sh in all_shapes:
        bend = sh["bend"]
        cells = sh["cells"]
        # Rule 1: bend clue must be at the bend cell of its L-shape, with matching size
        ok = True
        for bpos, bval in bends.items():
            if bpos in cells:
                if bpos != bend:
                    ok = False
                    break
                if bval > 0 and sh["size"] != bval:
                    ok = False
                    break
        if not ok:
            continue
        # Rule 2: arrow clue must be at one of the two endpoints, pointing toward the bend
        for apos, adir in arrows.items():
            if apos in cells:
                if apos not in sh["ends"] or sh["ends"][apos] != adir:
                    ok = False
                    break
        if ok:
            valid_shapes.append(sh)

    # Index shapes by minimum cell for exact cover backtracking
    by_cell: dict[tuple[int, int], list[dict]] = {(r, c): [] for r in range(n) for c in range(n)}
    for sh in valid_shapes:
        for cell in sh["cells"]:
            by_cell[cell].append(sh)

    all_cells = [(r, c) for r in range(n) for c in range(n)]
    sols: list[list[dict]] = []

    def bt(covered: set[tuple[int, int]], chosen: list[dict]) -> None:
        if len(sols) > 2:
            return
        # Pick first uncovered cell with fewest options (MRV)
        best_cell = None
        best_opts = None
        for cell in all_cells:
            if cell not in covered:
                opts = [sh for sh in by_cell[cell] if not (sh["cells"] & covered)]
                if best_opts is None or len(opts) < len(best_opts):
                    best_cell = cell
                    best_opts = opts
                    if not opts:
                        return
        if best_cell is None:
            sols.append(list(chosen))
            return
        for sh in best_opts:
            chosen.append(sh)
            bt(covered | set(sh["cells"]), chosen)
            chosen.pop()

    bt(set(), [])
    return sols


PUZZLES = [
    {
        "id": "SG-1",
        "name": "四弯对称 L 阵 (4×4)",
        "n": 4,
        "bends": {(0, 0): 4, (1, 3): 4, (3, 0): 4, (2, 3): 4},
        "arrows": {(0, 2): "L", (2, 1): "R"},
    },
    {
        "id": "SG-2",
        "name": "不等臂曲尺阵 (4×4)",
        "n": 4,
        "bends": {(0, 0): 5, (1, 3): 4, (3, 0): 4, (2, 1): 3},
        "arrows": {(0, 3): "L", (3, 3): "U"},
    },
]


def main() -> int:
    summary = []
    for pz in PUZZLES:
        sols = solve_sashigane(pz["n"], pz["bends"], pz["arrows"])
        if len(sols) != 1:
            print(f"FAIL {pz['id']}: expected 1 unique solution, got {len(sols)}", file=sys.stderr)
            return 1
        sol = sols[0]
        # Verify exact partition of 16 cells
        covered = set()
        for sh in sol:
            assert not (covered & set(sh["cells"])), "Overlap detected"
            covered |= set(sh["cells"])
        assert len(covered) == pz["n"] * pz["n"], "Incomplete coverage"
        summary.append({
            "id": pz["id"],
            "solutions": len(sols),
            "l_shapes": [
                {"bend": list(sh["bend"]), "size": sh["size"], "cells": sorted([list(c) for c in sh["cells"]])}
                for sh in sorted(sol, key=lambda s: s["bend"])
            ],
        })
    print(json.dumps({"status": "PASS", "puzzles": summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
