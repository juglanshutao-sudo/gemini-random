def _line_ok(line, n):
    if line.count(0) > n // 2 or line.count(1) > n // 2:
        return False
    for i in range(n - 2):
        if line[i] is not None and line[i] == line[i + 1] == line[i + 2]:
            return False
    return True


def validate_takuzu(grid):
    if not isinstance(grid, list) or not grid or len(grid) % 2 != 0:
        return False
    n = len(grid)
    if any(not isinstance(r, list) or len(r) != n for r in grid):
        return False
    rows, cols = set(), set()
    for r in range(n):
        row = grid[r]
        if any(type(v) is not int or v not in (0, 1) for v in row):
            return False
        if not _line_ok(row, n):
            return False
        rows.add(tuple(row))
    for c in range(n):
        col = [grid[r][c] for r in range(n)]
        if not _line_ok(col, n):
            return False
        cols.add(tuple(col))
    return len(rows) == n and len(cols) == n


def _partial_ok(g, n):
    comp_rows, comp_cols = set(), set()
    for r in range(n):
        if not _line_ok(g[r], n):
            return False
        if None not in g[r]:
            t = tuple(g[r])
            if t in comp_rows:
                return False
            comp_rows.add(t)
    for c in range(n):
        col = [g[r][c] for r in range(n)]
        if not _line_ok(col, n):
            return False
        if None not in col:
            t = tuple(col)
            if t in comp_cols:
                return False
            comp_cols.add(t)
    return True


def _propagate(g, n):
    """Apply forced Takuzu rules (pairs 00_->001, sandwiches 0_0->010, line completion)."""
    changed = True
    while changed:
        changed = False
        for r in range(n):
            row = g[r]
            for c in range(n):
                if row[c] is not None:
                    continue
                forced = None
                if c >= 2 and row[c - 1] is not None and row[c - 1] == row[c - 2]:
                    forced = 1 - row[c - 1]
                elif c + 2 < n and row[c + 1] is not None and row[c + 1] == row[c + 2]:
                    forced = 1 - row[c + 1]
                elif 0 < c < n - 1 and row[c - 1] is not None and row[c - 1] == row[c + 1]:
                    forced = 1 - row[c - 1]
                elif row.count(0) == n // 2:
                    forced = 1
                elif row.count(1) == n // 2:
                    forced = 0
                if forced is not None:
                    row[c] = forced
                    changed = True
        for c in range(n):
            col = [g[r][c] for r in range(n)]
            for r in range(n):
                if g[r][c] is not None:
                    continue
                forced = None
                if r >= 2 and col[r - 1] is not None and col[r - 1] == col[r - 2]:
                    forced = 1 - col[r - 1]
                elif r + 2 < n and col[r + 1] is not None and col[r + 1] == col[r + 2]:
                    forced = 1 - col[r + 1]
                elif 0 < r < n - 1 and col[r - 1] is not None and col[r - 1] == col[r + 1]:
                    forced = 1 - col[r - 1]
                elif col.count(0) == n // 2:
                    forced = 1
                elif col.count(1) == n // 2:
                    forced = 0
                if forced is not None:
                    g[r][c] = forced
                    col[r] = forced
                    changed = True
        if not _partial_ok(g, n):
            return False
    return True


def count_solutions(puzzle, limit=2):
    n = len(puzzle)
    if n == 0 or n % 2 != 0 or any(len(r) != n for r in puzzle):
        raise ValueError("Puzzle must be a non-empty even NxN grid")
    g = [[None if v is None else int(v) for v in row] for row in puzzle]
    if not _partial_ok(g, n):
        return 0, None
    found = []

    def dfs(board):
        if len(found) >= limit:
            return
        b = [row[:] for row in board]
        if not _propagate(b, n):
            return
        empty = [(r, c) for r in range(n) for c in range(n) if b[r][c] is None]
        if not empty:
            if validate_takuzu(b):
                found.append(b)
            return
        r, c = empty[0]
        for val in (0, 1):
            b[r][c] = val
            if _partial_ok(b, n):
                dfs(b)
            b[r][c] = None

    dfs(g)
    return len(found), (found[0] if found else None)


def solve_takuzu(puzzle):
    cnt, sol = count_solutions(puzzle, limit=1)
    return sol if cnt >= 1 else None
