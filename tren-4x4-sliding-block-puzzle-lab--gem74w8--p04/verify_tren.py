#!/usr/bin/env python3
"""P04 Exhaustive Verifier: Tren 4x4 Sliding-Block Train Puzzle"""

PUZZLES = [
    {"name": "TR-1", "clues": [(0, 0), (4, 0), (6, 2), (9, 2)]},
    {"name": "TR-2", "clues": [(3, 0), (4, 1), (5, 0), (6, 1)]},
]

def all_trains():
    res = []
    for r in range(4):
        for L in (2, 3):
            for c in range(5 - L):
                m = sum(1 << (r * 4 + c + dc) for dc in range(L))
                res.append(("H", r, c, L, m))
    for c in range(4):
        for L in (2, 3):
            for r in range(5 - L):
                m = sum(1 << ((r + dr) * 4 + c) for dr in range(L))
                res.append(("V", r, c, L, m))
    return res

TRAINS = all_trains()

def slide_count(tr, occ):
    orient, r, c, L, mask = tr
    other = occ & ~mask
    cnt = 0
    if orient == "H":
        cc = c - 1
        while cc >= 0 and not (other & (1 << (r * 4 + cc))): cnt += 1; cc -= 1
        cc = c + L
        while cc < 4 and not (other & (1 << (r * 4 + cc))): cnt += 1; cc += 1
    else:
        rr = r - 1
        while rr >= 0 and not (other & (1 << (rr * 4 + c))): cnt += 1; rr -= 1
        rr = r + L
        while rr < 4 and not (other & (1 << (rr * 4 + c))): cnt += 1; rr += 1
    return cnt

def solve(clues):
    cands = [[t for t in TRAINS if (t[4] & (1 << idx)) and all(not (t[4] & (1 << j)) for j, _ in clues if j != idx)] for idx, _ in clues]
    sols = []
    def bt(k, occ, ch):
        if k == len(clues):
            if all(slide_count(tr, occ) == tgt for tr, (_, tgt) in zip(ch, clues)):
                sols.append(tuple(ch))
            return
        for tr in cands[k]:
            if tr[4] & occ: continue
            bt(k + 1, occ | tr[4], ch + [tr])
    bt(0, 0, [])
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        s = solve(p["clues"])
        assert len(s) == 1, f"{p['name']} not unique: {len(s)}"
        print(f"{p['name']}: SOLUTIONS={len(s)} TRAINS={[(t[0],t[1],t[2],t[3]) for t in s[0]]}")
