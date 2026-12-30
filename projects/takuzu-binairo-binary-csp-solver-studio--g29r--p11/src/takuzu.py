def _check_board(grid):
    if not grid or len(grid) % 2 != 0:
        raise ValueError("Takuzu board must have even non-zero size")
    n = len(grid)
    if any(len(r) != n for r in grid):
        raise ValueError("Board must be square")
    for r in grid:
        for v in r:
            if isinstance(v, bool) or not isinstance(v, int) or v not in (-1, 0, 1):
                raise ValueError("Cells must be -1 (empty), 0, or 1")
    return n

def validate_takuzu(grid):
    try:
        n = _check_board(grid)
    except ValueError:
        return False
    half = n // 2
    rows_seen = set()
    for r in range(n):
        row = tuple(grid[r])
        if -1 in row or row.count(0) != half or row.count(1) != half:
            return False
        for c in range(n - 2):
            if row[c] == row[c + 1] == row[c + 2]:
                return False
        if row in rows_seen:
            return False
        rows_seen.add(row)
    cols_seen = set()
    for c in range(n):
        col = tuple(grid[r][c] for r in range(n))
        if col.count(0) != half or col.count(1) != half:
            return False
        for r in range(n - 2):
            if col[r] == col[r + 1] == col[r + 2]:
                return False
        if col in cols_seen:
            return False
        cols_seen.add(col)
    return True

def solve_takuzu(clues):
    n = _check_board(clues)
    half = n // 2
    g = [list(r) for r in clues]

    def line_ok(vals):
        if vals.count(0) > half or vals.count(1) > half:
            return False
        for i in range(n - 2):
            if vals[i] != -1 and vals[i] == vals[i + 1] == vals[i + 2]:
                return False
        return True

    def partial_ok(r, c):
        row = g[r]
        if not line_ok(row):
            return False
        col = [g[i][c] for i in range(n)]
        if not line_ok(col):
            return False
        if -1 not in row:
            rt = tuple(row)
            for rr in range(n):
                if rr != r and -1 not in g[rr] and tuple(g[rr]) == rt:
                    return False
        if -1 not in col:
            ct = tuple(col)
            for cc in range(n):
                if cc != c and all(g[i][cc] != -1 for i in range(n)) and tuple(g[i][cc] for i in range(n)) == ct:
                    return False
        return True

    def bt():
        for r in range(n):
            for c in range(n):
                if g[r][c] == -1:
                    for v in (0, 1):
                        g[r][c] = v
                        if partial_ok(r, c):
                            res = bt()
                            if res is not None:
                                return res
                        g[r][c] = -1
                    return None
        return [list(r) for r in g] if validate_takuzu(g) else None

    return bt()
