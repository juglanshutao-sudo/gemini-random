#!/usr/bin/env python3
"""Exhaustive Hamiltonian-path verifier for P03 Haisu 4x4 puzzles."""

def solve_haisu(rooms, clues, start, goal):
    """
    rooms: length-16 list of room IDs (0..R-1)
    clues: dict {cell_idx: k} requiring cell to be visited on the k-th distinct entry to its room
    start, goal: cell indices (0..15)
    """
    adj = [[] for _ in range(16)]
    for i in range(16):
        r, c = divmod(i, 4)
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                adj[i].append(nr * 4 + nc)

    num_rooms = max(rooms) + 1
    sols = []

    def dfs(u, visited_mask, path, prev_room, room_visits):
        if len(sols) > 2:
            return
        if len(path) == 16:
            if u == goal:
                sols.append(list(path))
            return
        for v in adj[u]:
            if visited_mask & (1 << v):
                continue
            if v == goal and len(path) < 15:
                continue
            rv = rooms[v]
            inc = 1 if rv != prev_room else 0
            nv = room_visits[rv] + inc
            if v in clues and clues[v] != nv:
                continue
            room_visits[rv] = nv
            path.append(v)
            dfs(v, visited_mask | (1 << v), path, rv, room_visits)
            path.pop()
            room_visits[rv] -= inc

    rv0 = [0] * num_rooms
    rv0[rooms[start]] = 1
    if start in clues and clues[start] != 1:
        return []
    dfs(start, 1 << start, [start], rooms[start], rv0)
    return sols


# Two verified unique-solution 4x4 Haisu puzzles
PUZZLES = {
    "HS-1": {
        "rooms": [
            0, 0, 1, 1,
            0, 2, 2, 1,
            3, 2, 2, 1,
            3, 3, 4, 4,
        ],
        "start": 0,
        "goal": 14,
        "clues": {6: 2, 9: 2},
    },
    "HS-2": {
        "rooms": [
            0, 0, 0, 1,
            2, 2, 0, 1,
            2, 3, 3, 1,
            4, 4, 3, 3,
        ],
        "start": 12,
        "goal": 2,
        "clues": {7: 1, 13: 2},
    },
}

if __name__ == "__main__":
    for name, pz in PUZZLES.items():
        sols = solve_haisu(pz["rooms"], pz["clues"], pz["start"], pz["goal"])
        print(f"{name}: SOLUTIONS={len(sols)} PATH={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("HAISU 4x4 VERIFIER PASS")
