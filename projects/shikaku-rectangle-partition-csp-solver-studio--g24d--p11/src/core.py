import random
from typing import Dict, List, Optional, Tuple


def candidate_rectangles(rows: int, cols: int, clues: List[Tuple[int, int, int]]) -> List[List[Tuple[int, int, int, int]]]:
    clue_set = {(r, c) for r, c, _ in clues}
    all_cands = []
    for idx, (cr, cc, area) in enumerate(clues):
        cands = []
        for h in range(1, area + 1):
            if area % h != 0:
                continue
            w = area // h
            if h > rows or w > cols:
                continue
            for r0 in range(max(0, cr - h + 1), min(rows - h, cr) + 1):
                for c0 in range(max(0, cc - w + 1), min(cols - w, cc) + 1):
                    r1, c1 = r0 + h - 1, c0 + w - 1
                    # Must contain ONLY this clue
                    ok = True
                    for or_, oc_ in clue_set:
                        if (or_, oc_) != (cr, cc) and r0 <= or_ <= r1 and c0 <= oc_ <= c1:
                            ok = False
                            break
                    if ok:
                        cands.append((r0, c0, r1, c1))
        all_cands.append(cands)
    return all_cands


def solve_shikaku(rows: int, cols: int, clues: List[Tuple[int, int, int]], max_solutions: int = 2) -> List[List[Tuple[int, int, int, int]]]:
    if sum(a for _, _, a in clues) != rows * cols:
        return []
    cands = candidate_rectangles(rows, cols, clues)
    if any(len(c) == 0 for c in cands):
        return []

    # Bitmask representation of grid cells
    cand_masks = []
    for clist in cands:
        mlist = []
        for (r0, c0, r1, c1) in clist:
            mk = 0
            for r in range(r0, r1 + 1):
                for c in range(c0, c1 + 1):
                    mk |= 1 << (r * cols + c)
            mlist.append((mk, (r0, c0, r1, c1)))
        cand_masks.append(mlist)

    n_clues = len(clues)
    solutions: List[List[Tuple[int, int, int, int]]] = []
    placed = [None] * n_clues

    def backtrack(used_mask: int, remaining: List[int]):
        if len(solutions) >= max_solutions:
            return
        if not remaining:
            solutions.append(list(placed))
            return
        # MRV heuristic: choose clue with fewest valid non-overlapping rectangles
        best_i = -1
        best_valid = None
        for ci in remaining:
            valid = [item for item in cand_masks[ci] if (item[0] & used_mask) == 0]
            if not valid:
                return
            if best_valid is None or len(valid) < len(best_valid):
                best_valid = valid
                best_i = ci
                if len(valid) == 1:
                    break
        next_rem = [x for x in remaining if x != best_i]
        for mk, rect in best_valid:
            placed[best_i] = rect
            backtrack(used_mask | mk, next_rem)
            placed[best_i] = None

    backtrack(0, list(range(n_clues)))
    return solutions


def generate_shikaku_puzzle(rows: int = 6, cols: int = 6, seed: int = 42):
    rng = random.Random(seed)
    # Partition grid into random rectangles by recursive splitting
    rects = [(0, 0, rows - 1, cols - 1)]
    while True:
        splittable = [r for r in rects if (r[2] - r[0] + 1) * (r[3] - r[1] + 1) > 4]
        if not splittable:
            break
        r0, c0, r1, c1 = rng.choice(splittable)
        rects.remove((r0, c0, r1, c1))
        h, w = r1 - r0 + 1, c1 - c0 + 1
        if h >= w and h > 1:
            cut = rng.randint(r0, r1 - 1)
            rects.append((r0, c0, cut, c1))
            rects.append((cut + 1, c0, r1, c1))
        else:
            cut = rng.randint(c0, c1 - 1)
            rects.append((r0, c0, r1, cut))
            rects.append((r0, cut + 1, r1, c1))
    clues = []
    for (r0, c0, r1, c1) in rects:
        cr = rng.randint(r0, r1)
        cc = rng.randint(c0, c1)
        clues.append((cr, cc, (r1 - r0 + 1) * (c1 - c0 + 1)))
    sols = solve_shikaku(rows, cols, clues, max_solutions=2)
    return {"rows": rows, "cols": cols, "clues": clues, "unique": len(sols) == 1, "solution": sols[0] if sols else []}
