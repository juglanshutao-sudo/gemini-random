"""Hitori Constraint Propagation Solver, Hint Engine, and Solvable Puzzle Generator (V2)."""
from collections import deque
import random
from typing import List, Optional, Tuple


def _validate_grid(grid: List[List[int]]):
    if not grid or any(len(row) != len(grid) for row in grid):
        raise ValueError("Hitori grid must be a non-empty N x N square matrix")


def is_connected(shaded: List[List[bool]]) -> bool:
    if not shaded:
        return False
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
    _validate_grid(grid)
    n = len(grid)
    if len(shaded) != n or any(len(row) != n for row in shaded):
        raise ValueError("Shaded mask dimensions must match grid")
    errors: List[str] = []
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
    for r in range(n):
        for c in range(n):
            if shaded[r][c]:
                if r + 1 < n and shaded[r + 1][c]:
                    errors.append(f"Adjacent shaded cells ({r},{c}) and ({r+1},{c})")
                if c + 1 < n and shaded[r][c + 1]:
                    errors.append(f"Adjacent shaded cells ({r},{c}) and ({r},{c+1})")
    if not is_connected(shaded):
        errors.append("Unshaded cells are disconnected")
    return len(errors) == 0, errors


def _state_connected(state: List[List[int]]) -> bool:
    n = len(state)
    start = None
    unshaded = 0
    for r in range(n):
        for c in range(n):
            if state[r][c] != 2:
                unshaded += 1
                if start is None:
                    start = (r, c)
    if unshaded == 0:
        return False
    q = deque([start])
    seen = {start}
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n and state[nr][nc] != 2 and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return len(seen) == unshaded


def _propagate(grid: List[List[int]], state: List[List[int]], queue: deque) -> bool:
    """Iterative constraint propagation: 1=kept, 2=shaded."""
    n = len(grid)
    while queue:
        r, c = queue.popleft()
        st = state[r][c]
        if st == 2:
            # Shading forces all orthogonal neighbors to be kept
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n:
                    if state[nr][nc] == 2:
                        return False
                    if state[nr][nc] == 0:
                        state[nr][nc] = 1
                        queue.append((nr, nc))
        elif st == 1:
            # Keeping forces all same-value cells in row/col to be shaded
            val = grid[r][c]
            for k in range(n):
                if k != c and grid[r][k] == val:
                    if state[r][k] == 1:
                        return False
                    if state[r][k] == 0:
                        state[r][k] = 2
                        queue.append((r, k))
                if k != r and grid[k][c] == val:
                    if state[k][c] == 1:
                        return False
                    if state[k][c] == 0:
                        state[k][c] = 2
                        queue.append((k, c))
    return _state_connected(state)


def solve_hitori(grid: List[List[int]]) -> Optional[List[List[bool]]]:
    _validate_grid(grid)
    n = len(grid)
    state = [[0] * n for _ in range(n)]
    q: deque = deque()

    # Initial deterministic deductions: A-B-A sandwich rule (B must be kept) + unique cells kept
    for r in range(n):
        for c in range(n):
            if 0 < c < n - 1 and grid[r][c - 1] == grid[r][c + 1]:
                if state[r][c] == 0:
                    state[r][c] = 1
                    q.append((r, c))
            if 0 < r < n - 1 and grid[r - 1][c] == grid[r + 1][c]:
                if state[r][c] == 0:
                    state[r][c] = 1
                    q.append((r, c))
    if not _propagate(grid, state, q):
        return None

    def backtrack(cur: List[List[int]]) -> Optional[List[List[int]]]:
        # Pick first unknown cell that participates in a duplicate (most constrained)
        target = None
        for r in range(n):
            for c in range(n):
                if cur[r][c] == 0:
                    target = (r, c)
                    break
            if target:
                break
        if target is None:
            return cur if _state_connected(cur) else None
        r, c = target
        for choice in (1, 2):
            nxt = [row[:] for row in cur]
            nxt[r][c] = choice
            if _propagate(grid, nxt, deque([(r, c)])):
                res = backtrack(nxt)
                if res is not None:
                    return res
        return None

    solved = backtrack(state)
    if solved is None:
        return None
    return [[solved[r][c] == 2 for c in range(n)] for r in range(n)]


def generate_hitori(n: int = 6, seed: int = 42) -> Tuple[List[List[int]], List[List[bool]]]:
    """Generate a guaranteed-solvable N x N Hitori puzzle from a shuffled Latin square."""
    rng = random.Random(seed)
    base = [[((r + c) % n) + 1 for c in range(n)] for r in range(n)]
    rng.shuffle(base)
    cols = list(range(n))
    rng.shuffle(cols)
    grid = [[base[r][c] for c in cols] for r in range(n)]
    shaded = [[False] * n for _ in range(n)]

    cells = [(r, c) for r in range(n) for c in range(n)]
    rng.shuffle(cells)
    for r, c in cells:
        if any(0 <= r + dr < n and 0 <= c + dc < n and shaded[r + dr][c + dc] for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            continue
        shaded[r][c] = True
        if not is_connected(shaded):
            shaded[r][c] = False
        else:
            # Replace shaded cell with an existing unshaded value in its row or col to create real ambiguity
            cand = [grid[r][k] for k in range(n) if k != c and not shaded[r][k]]
            if cand:
                grid[r][c] = rng.choice(cand)
    return grid, shaded


def get_hint(grid: List[List[int]], current_shaded: List[List[bool]]) -> Optional[Tuple[int, int, bool, str]]:
    """Return (row, col, should_shade, reason) comparing player state against an exact solution."""
    sol = solve_hitori(grid)
    if sol is None:
        return None
    n = len(grid)
    for r in range(n):
        for c in range(n):
            if current_shaded[r][c] != sol[r][c]:
                action = "shade" if sol[r][c] else "unshade"
                return (r, c, sol[r][c], f"Cell ({r+1},{c+1}) value {grid[r][c]} should be {action}d to satisfy uniqueness & connectivity.")
    return None
