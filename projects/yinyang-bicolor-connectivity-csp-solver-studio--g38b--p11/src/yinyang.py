from collections import deque


SAMPLE_PUZZLE = [
    [0, 1, -1, 1],
    [-1, -1, 0, -1],
    [0, -1, -1, 1],
    [0, 0, -1, 1],
]


def _is_connected(grid: list[list[int]], color: int) -> bool:
    h, w = len(grid), len(grid[0])
    cells = [(r, c) for r in range(h) for c in range(w) if grid[r][c] == color]
    if not cells:
        return True
    seen = {cells[0]}
    q = deque([cells[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] == color and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return len(seen) == len(cells)


def verify_solution(clues: list[list[int]], grid: list[list[int]]) -> bool:
    if not clues or not grid or len(clues) != len(grid):
        return False
    h, w = len(clues), len(clues[0])
    for r in range(h):
        if len(clues[r]) != w or len(grid[r]) != w:
            return False
        for c in range(w):
            if grid[r][c] not in (0, 1):
                return False
            if clues[r][c] in (0, 1) and grid[r][c] != clues[r][c]:
                return False
    # No 2x2 monochromatic square
    for r in range(h - 1):
        for c in range(w - 1):
            v = grid[r][c]
            if v == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1]:
                return False
    # Both colors must be orthogonally connected (and no alternating 2x2 checkerboard is allowed in classic Yin-Yang? Actually classic Yin-Yang forbids 2x2 checkerboard too only as derived theorem from single-connected planar graph!)
    return _is_connected(grid, 0) and _is_connected(grid, 1)


def solve_yinyang(clues: list[list[int]]) -> list[list[int]] | None:
    if not clues or not clues[0]:
        raise ValueError("Empty puzzle")
    h, w = len(clues), len(clues[0])
    for row in clues:
        if len(row) != w or any(v not in (-1, 0, 1) for v in row):
            raise ValueError("Invalid clue grid")
    grid = [row[:] for row in clues]

    def violates_2x2(r: int, c: int) -> bool:
        for rr in (r - 1, r):
            for cc in (c - 1, c):
                if 0 <= rr < h - 1 and 0 <= cc < w - 1:
                    vals = (grid[rr][cc], grid[rr][cc + 1], grid[rr + 1][cc], grid[rr + 1][cc + 1])
                    if -1 not in vals and len(set(vals)) == 1:
                        return True
        return False

    def backtrack(idx: int) -> bool:
        if idx == h * w:
            return _is_connected(grid, 0) and _is_connected(grid, 1)
        r, c = divmod(idx, w)
        if clues[r][c] in (0, 1):
            if violates_2x2(r, c):
                return False
            return backtrack(idx + 1)
        for color in (0, 1):
            grid[r][c] = color
            if not violates_2x2(r, c) and backtrack(idx + 1):
                return True
        grid[r][c] = -1
        return False

    return grid if backtrack(0) else None
