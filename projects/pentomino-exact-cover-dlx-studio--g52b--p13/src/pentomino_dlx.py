"""12-Pentomino Exact-Cover Solver using Knuth Algorithm X (MRV Heuristic)."""

PENTOMINOES: dict[str, list[tuple[int, int]]] = {
    "F": [(0, 1), (0, 2), (1, 0), (1, 1), (2, 1)],
    "I": [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    "L": [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1)],
    "N": [(0, 1), (1, 1), (2, 0), (2, 1), (3, 0)],
    "P": [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0)],
    "T": [(0, 0), (0, 1), (0, 2), (1, 1), (2, 1)],
    "U": [(0, 0), (0, 2), (1, 0), (1, 1), (1, 2)],
    "V": [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)],
    "W": [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2)],
    "X": [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)],
    "Y": [(0, 1), (1, 0), (1, 1), (2, 1), (3, 1)],
    "Z": [(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)],
}


def orientations(cells: list[tuple[int, int]]) -> list[tuple[tuple[int, int], ...]]:
    seen = set()
    pts = cells
    for flip in (1, -1):
        for rot in range(4):
            cur = []
            for r, c in pts:
                rr, cc = r, c * flip
                for _ in range(rot):
                    rr, cc = cc, -rr
                cur.append((rr, cc))
            mr = min(r for r, _ in cur)
            mc = min(c for _, c in cur)
            norm = tuple(sorted((r - mr, c - mc) for r, c in cur))
            seen.add(norm)
    return sorted(seen)


def solve_pentomino(rows: int = 6, cols: int = 10) -> list[list[str]] | None:
    if isinstance(rows, bool) or isinstance(cols, bool) or not isinstance(rows, int) or not isinstance(cols, int) or rows <= 0 or cols <= 0 or rows * cols != 60:
        raise ValueError("rows and cols must be positive integers with area == 60")
    X: dict[object, set[int]] = {p: set() for p in PENTOMINOES}
    for r in range(rows):
        for c in range(cols):
            X[(r, c)] = set()
    Y: dict[int, list[object]] = {}
    rid = 0
    for pname, base in PENTOMINOES.items():
        orients = orientations(base)
        if pname == "X":
            orients = orients[:1]  # symmetry breaking
        for shape in orients:
            max_r = max(r for r, _ in shape)
            max_c = max(c for _, c in shape)
            for r in range(rows - max_r):
                for c in range(cols - max_c):
                    if pname == "X" and (r > (rows - max_r) // 2 or c > (cols - max_c) // 2):
                        continue
                    cols_hit = [pname] + [(r + dr, c + dc) for dr, dc in shape]
                    Y[rid] = cols_hit
                    for col in cols_hit:
                        X[col].add(rid)
                    rid += 1

    def cover(col):
        removed = []
        for r in list(X[col]):
            for j in Y[r]:
                if j != col:
                    X[j].remove(r)
            removed.append(r)
        del X[col]
        return removed

    def uncover(col, removed):
        X[col] = set(removed)
        for r in reversed(removed):
            for j in Y[r]:
                if j != col:
                    X[j].add(r)

    sol_rows: list[int] = []

    def search() -> bool:
        if not X:
            return True
        col = min(X, key=lambda k: len(X[k]))
        if not X[col]:
            return False
        for r in list(X[col]):
            sol_rows.append(r)
            saved = []
            for j in Y[r]:
                if j in X:
                    saved.append((j, cover(j)))
            if search():
                return True
            for j, rem in reversed(saved):
                uncover(j, rem)
            sol_rows.pop()
        return False

    if not search():
        return None
    board = [[""] * cols for _ in range(rows)]
    for r in sol_rows:
        pname = Y[r][0]
        for rr, cc in Y[r][1:]:
            board[rr][cc] = pname
    return board
