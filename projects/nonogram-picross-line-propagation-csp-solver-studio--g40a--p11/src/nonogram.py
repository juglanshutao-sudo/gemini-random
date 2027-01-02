def _validate_clue(clue):
    if not isinstance(clue, (list, tuple)):
        raise ValueError("clue must be a list/tuple of ints")
    for c in clue:
        if isinstance(c, bool) or not isinstance(c, int) or c < 0:
            raise ValueError("clue values must be non-negative ints")
    if len(clue) > 1 and any(c == 0 for c in clue):
        raise ValueError("0 is not allowed inside a multi-run clue")


def line_possibilities(length, clue, current):
    if isinstance(length, bool) or not isinstance(length, int) or length < 0:
        raise ValueError("length must be an integer >= 0")
    if len(current) != length:
        raise ValueError("len(current) must equal length")
    for v in current:
        if isinstance(v, bool) or not isinstance(v, int) or v not in (-1, 0, 1):
            raise ValueError("current values must be in (-1, 0, 1)")
    _validate_clue(clue)
    clue = [c for c in clue if c > 0]
    if not clue:
        return [[0] * length] if all(v in (-1, 0) for v in current) else []
    out = []

    def dfs(idx, pos, row):
        if idx == len(clue):
            for k in range(pos, length):
                if current[k] == 1:
                    return
            out.append(row + [0] * (length - pos))
            return
        run = clue[idx]
        rem = sum(clue[idx + 1:]) + max(0, len(clue) - idx - 1)
        for start in range(pos, length - run - rem + 1):
            if any(current[k] == 1 for k in range(pos, start)):
                break
            if any(current[k] == 0 for k in range(start, start + run)):
                continue
            if start + run < length and current[start + run] == 1:
                continue
            nxt = row + [0] * (start - pos) + [1] * run
            if start + run < length:
                nxt.append(0)
                dfs(idx + 1, start + run + 1, nxt)
            else:
                dfs(idx + 1, start + run, nxt)

    dfs(0, 0, [])
    return out


def verify_nonogram(grid, row_clues, col_clues):
    if not grid or len(grid) != len(row_clues):
        return False
    h, w = len(grid), len(grid[0])
    if w != len(col_clues):
        return False
    for r in grid:
        if len(r) != w:
            return False
        for v in r:
            if isinstance(v, bool) or not isinstance(v, int) or v not in (0, 1):
                return False

    def runs(seq):
        res, cur = [], 0
        for v in seq:
            if v == 1:
                cur += 1
            elif cur:
                res.append(cur)
                cur = 0
        if cur:
            res.append(cur)
        return res or [0]

    for r in range(h):
        if runs(grid[r]) != (row_clues[r] or [0]):
            return False
    for c in range(w):
        if runs([grid[r][c] for r in range(h)]) != (col_clues[c] or [0]):
            return False
    return True


def solve_nonogram(row_clues, col_clues):
    h, w = len(row_clues), len(col_clues)
    for c in row_clues:
        _validate_clue(c)
    for c in col_clues:
        _validate_clue(c)
    grid = [[-1] * w for _ in range(h)]

    def propagate(g):
        changed = True
        while changed:
            changed = False
            for r in range(h):
                poss = line_possibilities(w, row_clues[r], g[r])
                if not poss:
                    return False
                for c in range(w):
                    vals = {p[c] for p in poss}
                    if len(vals) == 1 and g[r][c] == -1:
                        g[r][c] = next(iter(vals))
                        changed = True
            for c in range(w):
                col = [g[r][c] for r in range(h)]
                poss = line_possibilities(h, col_clues[c], col)
                if not poss:
                    return False
                for r in range(h):
                    vals = {p[r] for p in poss}
                    if len(vals) == 1 and g[r][c] == -1:
                        g[r][c] = next(iter(vals))
                        changed = True
        return True

    def backtrack(g):
        if not propagate(g):
            return None
        for r in range(h):
            for c in range(w):
                if g[r][c] == -1:
                    for val in (1, 0):
                        g2 = [row[:] for row in g]
                        g2[r][c] = val
                        ans = backtrack(g2)
                        if ans is not None:
                            return ans
                    return None
        return g

    return backtrack(grid)
