from collections import deque

def validate_fillomino(grid):
    rows, cols = len(grid), len(grid[0])
    seen = [[False] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            val = grid[r][c]
            if not isinstance(val, int) or val <= 0:
                return False
            if seen[r][c]:
                continue
            q = deque([(r, c)])
            seen[r][c] = True
            comp = []
            while q:
                cr, cc = q.popleft()
                comp.append((cr, cc))
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == val:
                        seen[nr][nc] = True
                        q.append((nr, nc))
            if len(comp) != val:
                return False
    return True

def solve_fillomino(clues, max_val=6):
    rows, cols = len(clues), len(clues[0])
    grid = [list(row) for row in clues]

    def component_info(r, c, val):
        q = deque([(r, c)])
        vis = {(r, c)}
        liberties = 0
        while q:
            cr, cc = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    if grid[nr][nc] == val and (nr, nc) not in vis:
                        vis.add((nr, nc))
                        q.append((nr, nc))
                    elif grid[nr][nc] == 0:
                        liberties += 1
        return len(vis), liberties

    def partial_ok():
        seen = [[False] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                v = grid[r][c]
                if v == 0 or seen[r][c]:
                    continue
                q = deque([(r, c)])
                seen[r][c] = True
                sz = 0
                has_zero_nbr = False
                while q:
                    cr, cc = q.popleft()
                    sz += 1
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < rows and 0 <= nc < cols:
                            if grid[nr][nc] == v and not seen[nr][nc]:
                                seen[nr][nc] = True
                                q.append((nr, nc))
                            elif grid[nr][nc] == 0:
                                has_zero_nbr = True
                if sz > v:
                    return False
                if sz < v and not has_zero_nbr:
                    return False
        return True

    def backtrack():
        if not partial_ok():
            return None
        empty = None
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == 0:
                    empty = (r, c)
                    break
            if empty:
                break
        if empty is None:
            return [list(row) for row in grid] if validate_fillomino(grid) else None
        r, c = empty
        # Prefer neighbor values first for fast polyomino growth
        cand = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] > 0 and grid[nr][nc] not in cand:
                cand.append(grid[nr][nc])
        for v in range(1, max_val + 1):
            if v not in cand:
                cand.append(v)
        for v in cand:
            grid[r][c] = v
            res = backtrack()
            if res is not None:
                return res
            grid[r][c] = 0
        return None

    return backtrack()
