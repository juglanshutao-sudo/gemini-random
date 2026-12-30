from collections import deque

def _validate_rooms(rows, cols, rooms):
    room_of = {}
    for idx, rm in enumerate(rooms):
        clue = rm.get("clue")
        if clue is not None and (clue < 0 or clue > len(rm["cells"])):
            raise ValueError(f"Invalid clue {clue} for room {idx}")
        for r, c in rm["cells"]:
            if not (0 <= r < rows and 0 <= c < cols):
                raise ValueError(f"Cell {(r, c)} out of bounds")
            if (r, c) in room_of:
                raise ValueError(f"Overlapping room at {(r, c)}")
            room_of[(r, c)] = idx
    if len(room_of) != rows * cols:
        raise ValueError("Rooms must partition the entire grid")
    return room_of

def is_valid_heyawake_solution(rows, cols, rooms, grid):
    room_of = _validate_rooms(rows, cols, rooms)
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] not in (0, 1):
                return False, f"incomplete cell at {(r, c)}"
    for idx, rm in enumerate(rooms):
        b_cnt = sum(1 for r, c in rm["cells"] if grid[r][c] == 1)
        if rm.get("clue") is not None and b_cnt != rm["clue"]:
            return False, f"room {idx} black count {b_cnt} != {rm['clue']}"
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1:
                if r + 1 < rows and grid[r + 1][c] == 1:
                    return False, "adjacent black cells vertically"
                if c + 1 < cols and grid[r][c + 1] == 1:
                    return False, "adjacent black cells horizontally"
    whites = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 0]
    if whites:
        seen = {whites[0]}
        q = deque([whites[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and (nr, nc) not in seen:
                    seen.add((nr, nc)); q.append((nr, nc))
        if len(seen) != len(whites):
            return False, "white cells disconnected"
    for r in range(rows):
        seen_rooms = set()
        for c in range(cols):
            if grid[r][c] == 0:
                seen_rooms.add(room_of[(r, c)])
                if len(seen_rooms) >= 3:
                    return False, f"row {r} white corridor spans >= 3 rooms"
            else:
                seen_rooms.clear()
    for c in range(cols):
        seen_rooms = set()
        for r in range(rows):
            if grid[r][c] == 0:
                seen_rooms.add(room_of[(r, c)])
                if len(seen_rooms) >= 3:
                    return False, f"col {c} white corridor spans >= 3 rooms"
            else:
                seen_rooms.clear()
    return True, "ok"

def solve_heyawake(rows, cols, rooms, limit=2):
    room_of = _validate_rooms(rows, cols, rooms)
    grid = [[-1] * cols for _ in range(rows)]
    solutions = []

    def partial_ok(r, c, val):
        if val == 1:
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 1:
                    return False
        rm = rooms[room_of[(r, c)]]
        clue = rm.get("clue")
        if clue is not None:
            b = sum(1 for rr, cc in rm["cells"] if grid[rr][cc] == 1)
            u = sum(1 for rr, cc in rm["cells"] if grid[rr][cc] == -1)
            if b > clue or b + u < clue:
                return False
        if val == 0:
            for axis in (0, 1):
                s_rooms = {room_of[(r, c)]}
                if axis == 0:
                    cc = c - 1
                    while cc >= 0 and grid[r][cc] == 0: s_rooms.add(room_of[(r, cc)]); cc -= 1
                    cc = c + 1
                    while cc < cols and grid[r][cc] == 0: s_rooms.add(room_of[(r, cc)]); cc += 1
                else:
                    rr = r - 1
                    while rr >= 0 and grid[rr][c] == 0: s_rooms.add(room_of[(rr, c)]); rr -= 1
                    rr = r + 1
                    while rr < rows and grid[rr][c] == 0: s_rooms.add(room_of[(rr, c)]); rr += 1
                if len(s_rooms) >= 3:
                    return False
        return True

    def backtrack(pos):
        if len(solutions) >= limit:
            return
        if pos == rows * cols:
            ok, _ = is_valid_heyawake_solution(rows, cols, rooms, grid)
            if ok:
                solutions.append([row[:] for row in grid])
            return
        r, c = divmod(pos, cols)
        for val in (0, 1):
            grid[r][c] = val
            if partial_ok(r, c, val):
                backtrack(pos + 1)
            grid[r][c] = -1

    backtrack(0)
    return solutions
