"""Hitori Constraint Propagation & Connectivity Solver Engine."""
from collections import deque
from typing import List, Optional, Tuple


def is_connected(shaded: List[List[bool]]) -> bool:
    n = len(shaded)
    start = None
    unshaded_count = 0
    for r in range(n):
        for c in range(n):
            if not shaded[r][c]:
                unshaded_count += 1
                if start is None:
                    start = (r, c)
    if unshaded_count == 0:
        return False
    q = deque([start])
    seen = {start}
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and not shaded[nr][nc] and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return len(seen) == unshaded_count


def validate_solution(grid: List[List[int]], shaded: List[List[bool]]) -> Tuple[bool, List[str]]:
    n = len(grid)
    errors: List[str] = []
    # Rule 1: no duplicate unshaded numbers in any row/col
    for r in range(n):
        seen = set()
        for c in range(n):
            if not shaded[r][c]:
                if grid[r][c] in seen:
                    errors.append(f"Row {r} duplicate value {grid[r][c]}")
                seen.add(grid[r][c])
    for c in range(n):
        seen = set()
        for r in range(n):
            if not shaded[r][c]:
                if grid[r][c] in seen:
                    errors.append(f"Col {c} duplicate value {grid[r][c]}")
                seen.add(grid[r][c])
    # Rule 2: no orthogonally adjacent shaded cells
    for r in range(n):
        for c in range(n):
            if shaded[r][c]:
                if r + 1 < n and shaded[r + 1][c]:
                    errors.append(f"Adjacent shaded cells ({r},{c}) and ({r+1},{c})")
                if c + 1 < n and shaded[r][c + 1]:
                    errors.append(f"Adjacent shaded cells ({r},{c}) and ({r},{c+1})")
    # Rule 3: unshaded cells form a single 4-connected component
    if not is_connected(shaded):
        errors.append("Unshaded cells are disconnected")
    return len(errors) == 0, errors


def solve_hitori(grid: List[List[int]]) -> Optional[List[List[bool]]]:
    n = len(grid)
    # 0 = unknown, 1 = unshaded (kept), 2 = shaded (black)
    state = [[0] * n for _ in range(n)]

    def can_shade(r, c):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and state[nr][nc] == 2:
                return False
        return True

    def can_keep(r, c):
        val = grid[r][c]
        for k in range(n):
            if k != c and state[r][k] == 1 and grid[r][k] == val:
                return False
            if k != r and state[k][c] == 1 and grid[k][c] == val:
                return False
        return True

    def partial_connected():
        shaded = [[state[r][c] == 2 for c in range(n)] for r in range(n)]
        return is_connected(shaded)

    def backtrack(idx: int) -> bool:
        if idx == n * n:
            return partial_connected()
        r, c = divmod(idx, n)
        # Try keeping first
        if can_keep(r, c):
            state[r][c] = 1
            if backtrack(idx + 1):
                return True
            state[r][c] = 0
        # Try shading
        if can_shade(r, c):
            state[r][c] = 2
            if partial_connected() and backtrack(idx + 1):
                return True
            state[r][c] = 0
        return False

    if backtrack(0):
        return [[state[r][c] == 2 for c in range(n)] for r in range(n)]
    return None
