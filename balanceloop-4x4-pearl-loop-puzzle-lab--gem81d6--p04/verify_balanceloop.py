#!/usr/bin/env python3
"""
P04: Balance Loop 4x4 Pearl Loop Puzzle — Exhaustive Unique-Solution Verifier
Batch: 20270101-gem-81d6 (gem81d6)
"""
EDGES = []
for r in range(4):
    for c in range(3):
        EDGES.append(((r, c), (r, c + 1)))
for r in range(3):
    for c in range(4):
        EDGES.append(((r, c), (r + 1, c)))


def enum_all_simple_loops():
    adj = {(r, c): [] for r in range(4) for c in range(4)}
    for u, v in EDGES:
        adj[u].append(v); adj[v].append(u)
    cells = [(r, c) for r in range(4) for c in range(4)]
    loops = []
    for idx, start in enumerate(cells):
        allowed = set(cells[idx:])
        def dfs(curr, path, visited):
            for nxt in adj[curr]:
                if nxt == start and len(path) >= 4:
                    if path[1] < path[-1]:
                        loops.append(tuple(path))
                elif nxt in allowed and nxt not in visited:
                    visited.add(nxt); path.append(nxt)
                    dfs(nxt, path, visited)
                    path.pop(); visited.remove(nxt)
        dfs(start, [start], {start})
    return loops


ALL_LOOPS = enum_all_simple_loops()


def straight_arm_lengths(loop, pos_idx):
    n = len(loop)
    def arm(step):
        r0, c0 = loop[pos_idx]
        r1, c1 = loop[(pos_idx + step) % n]
        dr, dc = r1 - r0, c1 - c0
        length = 1
        cur = (pos_idx + step) % n
        while True:
            nxt = (cur + step) % n
            if loop[nxt][0] - loop[cur][0] == dr and loop[nxt][1] - loop[cur][1] == dc:
                length += 1
                cur = nxt
            else:
                break
        return length
    return arm(1), arm(-1)


def check_balance_loop(loop, pearls):
    """
    pearls: dict {(r, c): ('W'|'B', num_or_None)}
    Rules:
      1. Loop must pass through every pearl.
      2. White ('W'): the two straight segments leaving the pearl have EQUAL length.
      3. Black ('B'): the two straight segments leaving the pearl have UNEQUAL length.
      4. If num is given, sum of the two straight segment lengths equals num.
    """
    pos = {cell: i for i, cell in enumerate(loop)}
    for cell, (color, num) in pearls.items():
        if cell not in pos:
            return False
        a1, a2 = straight_arm_lengths(loop, pos[cell])
        if color == "W" and a1 != a2:
            return False
        if color == "B" and a1 == a2:
            return False
        if num is not None and (a1 + a2) != num:
            return False
    return True


PUZZLES = [
    {
        "id": "BL-1",
        "pearls": {
            (0, 0): ("B", 5),
            (1, 1): ("W", 2),
            (2, 1): ("B", 3),
        },
    },
    {
        "id": "BL-2",
        "pearls": {
            (0, 1): ("W", 2),
            (2, 3): ("B", 3),
            (3, 0): ("B", 3),
        },
    },
]


def solve(pz):
    return [lp for lp in ALL_LOOPS if check_balance_loop(lp, pz["pearls"])]


if __name__ == "__main__":
    print(f"Total simple cycles on 4x4 grid: {len(ALL_LOOPS)}")
    for pz in PUZZLES:
        sols = solve(pz)
        print(f"{pz['id']}: SOLUTIONS={len(sols)} LOOP={sols[0] if sols else None}")
