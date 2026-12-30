PUZZLES = {
    "FW-1": [(0, 0, 4), (1, 2, 3), (2, 1, 2), (3, 3, 3)],
    "FW-2": [(3, 1, 3), (2, 0, 3), (3, 2, 4), (2, 3, 2)],
}

def solve(clues, N=4):
    clue_set = {(r, c): v for r, c, v in clues}
    assert sum(v for _, _, v in clues) + len(clues) == N * N
    sols = []
    used = set(clue_set.keys())

    def backtrack(idx, assign):
        if idx == len(clues):
            if len(used) == N * N:
                sols.append(dict(assign))
            return
        r, c, val = clues[idx]
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        rays = []
        for dr, dc in dirs:
            cells = []
            nr, nc = r + dr, c + dc
            while 0 <= nr < N and 0 <= nc < N and (nr, nc) not in used:
                cells.append((nr, nc))
                nr += dr
                nc += dc
            rays.append(cells)
        m0, m1, m2, m3 = [len(x) for x in rays]
        for l0 in range(min(val, m0) + 1):
            for l1 in range(min(val - l0, m1) + 1):
                for l2 in range(min(val - l0 - l1, m2) + 1):
                    l3 = val - l0 - l1 - l2
                    if l3 <= m3:
                        added = rays[0][:l0] + rays[1][:l1] + rays[2][:l2] + rays[3][:l3]
                        for cell in added:
                            used.add(cell)
                        assign[(r, c)] = (l0, l1, l2, l3)
                        backtrack(idx + 1, assign)
                        del assign[(r, c)]
                        for cell in added:
                            used.remove(cell)

    backtrack(0, {})
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES.items():
        sols = solve(clues)
        print(f"{name}: SOLUTIONS={len(sols)} -> {sols[0]}")
        assert len(sols) == 1, f"{name} must have unique solution!"
