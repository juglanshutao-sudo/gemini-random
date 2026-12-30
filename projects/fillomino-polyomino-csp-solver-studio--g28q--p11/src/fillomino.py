from collections import deque

def _check_grid_shape(grid):
    if not grid or not isinstance(grid, (list, tuple)):
        raise ValueError("Grid must be a non-empty 2D sequence")
    cols = len(grid[0]) if isinstance(grid[0], (list, tuple)) else 0
    if cols == 0 or any(not isinstance(row, (list, tuple)) or len(row) != cols for row in grid):
        raise ValueError("Grid must be rectangular and non-empty")
    for row in grid:
        for v in row:
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ValueError("Grid entries must be non-negative integers (not bool)")
    return len(grid), cols

def validate_fillomino(grid):
    try:
        rows, cols = _check_grid_shape(grid)
    except ValueError:
        return False
    seen = [[False] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            val = grid[r][c]
            if val <= 0:
                return False
            if seen[r][c]:
                continue
            q = deque([(r, c)])
            seen[r][c] = True
            sz = 0
            while q:
                cr, cc = q.popleft()
                sz += 1
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == val:
                        seen[nr][nc] = True
                        q.append((nr, nc))
            if sz != val:
                return False
    return True

def solve_fillomino(clues, max_val=6):
    rows, cols = _check_grid_shape(clues)
    if isinstance(max_val, bool) or not isinstance(max_val, int) or max_val < 1:
        raise ValueError("max_val must be a positive integer")
    grid = [list(row) for row in clues]

    def partial_ok():
        seen = [[False] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                v = grid[r][c]
                if v == 0 or seen[r][c]:
                    continue
                q = deque([(r, c)])
                seen[r][c] = True
                comp = [(r, c)]
                while q:
                    cr, cc = q.popleft()
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == v:
                            seen[nr][nc] = True
                            q.append((nr, nc))
                            comp.append((nr, nc))
                if len(comp) > v:
                    return False
                if len(comp) < v:
                    # Reachable-space upper-bound pruning (cells with value v or 0)
                    rq = deque(comp)
                    rvis = set(comp)
                    while rq and len(rvis) < v:
                        cr, cc = rq.popleft()
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            nr, nc = cr + dr, cc + dc
                            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in rvis and grid[nr][nc] in (0, v):
                                rvis.add((nr, nc))
                                rq.append((nr, nc))
                    if len(rvis) < v:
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
