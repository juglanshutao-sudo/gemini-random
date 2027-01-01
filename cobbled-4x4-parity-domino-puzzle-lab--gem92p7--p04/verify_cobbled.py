#!/usr/bin/env python3
"""Exact solver and unique-puzzle miner for Cobbled 4x4 Parity Domino Puzzle.

Rules (4x4 grid partitioned into 8 dominoes):
1. Every domino contains exactly 1 shaded cell and 1 unshaded cell.
2. All 8 shaded cells form a single orthogonally connected component.
3. No 2x2 block of cells is completely shaded (optional per layout; verified below).
4. Numbered clue cells (unshaded or shaded) specify the exact count of
   orthogonally adjacent shaded cells (0..4).
"""
from collections import deque

DOMINOES_A = [
    (0, 1), (2, 6), (3, 7), (4, 8),
    (5, 9), (10, 11), (12, 13), (14, 15),
]

DOMINOES_B = [
    (0, 4), (1, 2), (3, 7), (5, 6),
    (8, 12), (9, 13), (10, 11), (14, 15),
]


def neighbors(idx):
    r, c = divmod(idx, 4)
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < 4 and 0 <= nc < 4:
            yield nr * 4 + nc


def is_connected(mask):
    start = (mask & -mask).bit_length() - 1
    seen = 1 << start
    q = deque([start])
    while q:
        u = q.popleft()
        for v in neighbors(u):
            b = 1 << v
            if (mask & b) and not (seen & b):
                seen |= b
                q.append(v)
    return seen == mask


def has_2x2_shaded(mask):
    for r in range(3):
        for c in range(3):
            b = (1 << (r * 4 + c)) | (1 << (r * 4 + c + 1)) | (1 << ((r + 1) * 4 + c)) | (1 << ((r + 1) * 4 + c + 1))
            if (mask & b) == b:
                return True
    return False


def enumerate_valid(dominoes, forbid_2x2=True):
    valid = []
    for bits in range(256):
        mask = 0
        for i, (u, v) in enumerate(dominoes):
            cell = v if (bits >> i) & 1 else u
            mask |= 1 << cell
        if forbid_2x2 and has_2x2_shaded(mask):
            continue
        if is_connected(mask):
            valid.append(mask)
    return valid


def ortho_shaded_count(mask, idx):
    return sum(1 for v in neighbors(idx) if (mask >> v) & 1)


def solve_count(valid_masks, clues):
    sols = []
    for m in valid_masks:
        ok = True
        for idx, val in clues.items():
            if ortho_shaded_count(m, idx) != val:
                ok = False
                break
        if ok:
            sols.append(m)
    return sols


def mine_unique(valid_masks, target_idx=0):
    target = valid_masks[target_idx]
    all_clues = {i: ortho_shaded_count(target, i) for i in range(16)}
    # Greedy minimal clue set
    chosen = {}
    remaining = list(valid_masks)
    while len(remaining) > 1:
        best_i, best_rem = None, None
        for i in range(16):
            if i in chosen:
                continue
            rem = [m for m in remaining if ortho_shaded_count(m, i) == all_clues[i]]
            if best_rem is None or len(rem) < len(best_rem):
                best_i, best_rem = i, rem
        if best_i is None or len(best_rem) == len(remaining):
            return None, None
        chosen[best_i] = all_clues[best_i]
        remaining = best_rem
    # Prune redundant clues
    for i in list(chosen.keys()):
        trial = {k: v for k, v in chosen.items() if k != i}
        if len(solve_count(valid_masks, trial)) == 1:
            chosen = trial
    return chosen, target


if __name__ == "__main__":
    for name, doms in [("CB-1", DOMINOES_A), ("CB-2", DOMINOES_B)]:
        valid = enumerate_valid(doms, forbid_2x2=True)
        print(f"{name}: VALID_STATES={len(valid)}")
        assert len(valid) > 0, f"No valid states for {name}"
        clues, target = mine_unique(valid, target_idx=len(valid) // 3)
        sols = solve_count(valid, clues)
        assert len(sols) == 1 and sols[0] == target
        grid = [1 if (target >> i) & 1 else 0 for i in range(16)]
        print(f"{name}: SOLUTIONS={len(sols)} CLUES={clues} MASK={target} GRID={grid}")
    print("COBBLED 4x4 SELF-TEST PASS")
