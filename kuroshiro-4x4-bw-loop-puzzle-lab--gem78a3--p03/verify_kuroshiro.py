#!/usr/bin/env python3
"""
P03: Kuroshiro 4x4 Exhaustive Unique-Solution Verifier
Rules (Nikoli Kuroshiro):
- Draw a single closed non-intersecting orthogonal loop passing through ALL circles.
- Loop goes straight through empty cells? No, loop may turn anywhere except:
  - At every Black (B) circle, the loop must TURN 90 degrees.
  - At every White (W) circle, the loop must GO STRAIGHT.
- Consecutive circles visited along the loop must alternate colors (B -> W -> B -> ...).
"""
EDGES = []
for r in range(4):
    for c in range(4):
        u = r * 4 + c
        if c + 1 < 4:
            EDGES.append((u, u + 1))
        if r + 1 < 4:
            EDGES.append((u, u + 4))

ADJ = [[] for _ in range(16)]
for idx, (u, v) in enumerate(EDGES):
    ADJ[u].append((v, idx))
    ADJ[v].append((u, idx))


def solve_kuroshiro(circles: dict):
    start = min(circles.keys())
    n_circles = len(circles)
    solutions = set()

    def is_turn(prev_u, cur, next_v):
        r0, c0 = divmod(prev_u, 4)
        r1, c1 = divmod(cur, 4)
        r2, c2 = divmod(next_v, 4)
        return (r1 - r0) != (r2 - r1) or (c1 - c0) != (c2 - c1)

    visited = [False] * 16
    visited[start] = True

    def dfs(cur, first_nbr, prev_u, last_color, circ_count, edge_mask):
        for nxt, eidx in ADJ[cur]:
            if nxt == prev_u:
                continue
            if nxt == start:
                if circ_count != n_circles or first_nbr == -1:
                    continue
                if cur in circles:
                    t = is_turn(prev_u, cur, nxt)
                    if (circles[cur] == "B" and not t) or (circles[cur] == "W" and t):
                        continue
                if last_color == circles[start]:
                    continue
                t0 = is_turn(cur, start, first_nbr)
                if (circles[start] == "B" and not t0) or (circles[start] == "W" and t0):
                    continue
                solutions.add(edge_mask | (1 << eidx))
                continue
            if visited[nxt]:
                continue
            if cur != start and cur in circles:
                t = is_turn(prev_u, cur, nxt)
                if (circles[cur] == "B" and not t) or (circles[cur] == "W" and t):
                    continue
            nxt_last = last_color
            nxt_cc = circ_count
            if nxt in circles:
                if circles[nxt] == last_color:
                    continue
                nxt_last = circles[nxt]
                nxt_cc += 1
            visited[nxt] = True
            dfs(nxt, nxt if first_nbr == -1 else first_nbr, cur, nxt_last, nxt_cc, edge_mask | (1 << eidx))
            visited[nxt] = False

    dfs(start, -1, -1, circles[start], 1, 0)
    return sorted(solutions)


PUZZLES = {
    "KS-1": {2: "W", 6: "W", 7: "B", 9: "B", 12: "B", 14: "W"},
    "KS-2": {0: "B", 1: "W", 7: "B", 8: "W", 9: "W", 13: "B"},
}

if __name__ == "__main__":
    for name, circ in PUZZLES.items():
        sols = solve_kuroshiro(circ)
        edges = [EDGES[i] for i in range(24) if sols and (sols[0] >> i) & 1]
        print(f"{name}: SOLUTIONS={len(sols)} LEN={len(edges)} EDGES={edges}")
        assert len(sols) == 1, f"{name} must have unique solution"
    print("KUROSHIRO VERIFIER PASS")
