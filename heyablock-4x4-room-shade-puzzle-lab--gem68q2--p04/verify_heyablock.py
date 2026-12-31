#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for 4x4 Heyablock puzzles."""
from collections import deque

def is_connected(cells):
    if not cells:
        return True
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

def solve_heyablock(room_id, room_clues, fixed_black=(), fixed_white=()):
    rooms = {}
    for idx, r in enumerate(room_id):
        rooms.setdefault(r, []).append(idx)
    fb_mask = sum(1 << i for i in fixed_black)
    fw_mask = sum(1 << i for i in fixed_white)

    sols = []
    for mask in range(1 << 16):
        if (mask & fb_mask) != fb_mask or (mask & fw_mask) != 0:
            continue
        ok = True
        for r, cells in rooms.items():
            blacks = [(i // 4, i % 4) for i in cells if (mask >> i) & 1]
            if r in room_clues and len(blacks) != room_clues[r]:
                ok = False; break
            if blacks and not is_connected(blacks):
                ok = False; break
        if not ok:
            continue
        for i in range(16):
            if not ((mask >> i) & 1):
                continue
            r, c = i // 4, i % 4
            for dr, dc in ((1, 0), (0, 1)):
                nr, nc = r + dr, c + dc
                if nr < 4 and nc < 4:
                    j = nr * 4 + nc
                    if ((mask >> j) & 1) and room_id[i] != room_id[j]:
                        ok = False; break
            if not ok:
                break
        if not ok:
            continue
        whites = [(i // 4, i % 4) for i in range(16) if not ((mask >> i) & 1)]
        if not whites or not is_connected(whites):
            continue
        sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

PUZZLES = [
    ("HB-1", [0,0,1,1, 0,2,2,1, 3,2,4,4, 3,3,4,4], {0: 2, 1: 2, 2: 0, 3: 2, 4: 2}, (0, 2), ()),
    ("HB-2", [0,0,0,1, 2,2,0,1, 2,3,3,1, 2,3,4,4], {0: 1, 1: 1, 2: 3, 3: 0, 4: 2}, (), ()),
]

if __name__ == "__main__":
    for name, rid, clues, fb, fw in PUZZLES:
        sols = solve_heyablock(rid, clues, fb, fw)
        print(f"{name}: SOLUTIONS={len(sols)} SAMPLE={sols[0] if sols else []}")
        assert len(sols) == 1, f"{name} expected 1, got {len(sols)}"
    print("HEYABLOCK VERIFIER PASS")
