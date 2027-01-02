from collections import deque
from typing import List, Optional, Tuple

def validate_grid(clues: List[List[Optional[int]]]) -> Tuple[int, int]:
    if not clues or not clues[0]:
        raise ValueError("Grid must be non-empty")
    cols = len(clues[0])
    if any(len(row) != cols for row in clues):
        raise ValueError("Grid must be rectangular")
    for row in clues:
        for v in row:
            if v is not None:
                if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                    raise ValueError(f"Invalid Kurodoko clue: {v!r}")
    return len(clues), cols

def visible_white_count(board: List[List[int]], r: int, c: int) -> int:
    rows, cols = len(board), len(board[0])
    cnt = 1
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        while 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] == 0:
            cnt += 1
            nr += dr; nc += dc
    return cnt

def is_white_connected(board: List[List[int]]) -> bool:
    rows, cols = len(board), len(board[0])
    whites = [(r, c) for r in range(rows) for c in range(cols) if board[r][c] == 0]
    if not whites:
        return False
    seen = {whites[0]}
    q = deque([whites[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] == 0 and (nr, nc) not in seen:
                seen.add((nr, nc)); q.append((nr, nc))
    return len(seen) == len(whites)

def verify_solution(clues: List[List[Optional[int]]], board: List[List[int]]) -> bool:
    rows, cols = validate_grid(clues)
    if len(board) != rows or any(len(row) != cols for row in board):
        return False
    if any(v not in (0, 1) or isinstance(v, bool) for row in board for v in row):
        return False
    for r in range(rows):
        for c in range(cols):
            if clues[r][c] is not None:
                if board[r][c] != 0 or visible_white_count(board, r, c) != clues[r][c]:
                    return False
            if board[r][c] == 1:
                for dr, dc in ((1, 0), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if nr < rows and nc < cols and board[nr][nc] == 1:
                        return False
    return is_white_connected(board)

def solve_kurodoko(clues: List[List[Optional[int]]], max_solutions: int = 2) -> List[List[List[int]]]:
    rows, cols = validate_grid(clues)
    if max_solutions < 1:
        raise ValueError("max_solutions must be >= 1")
    board = [[0] * cols for _ in range(rows)]
    clue_cells = [(r, c, clues[r][c]) for r in range(rows) for c in range(cols) if clues[r][c] is not None]
    free_cells = [(r, c) for r in range(rows) for c in range(cols) if clues[r][c] is None]
    solutions: List[List[List[int]]] = []

    def backtrack(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(free_cells):
            if verify_solution(clues, board):
                solutions.append([row[:] for row in board])
            return
        r, c = free_cells[idx]
        board[r][c] = 0
        backtrack(idx + 1)
        adj_black = any(0 <= r + dr < rows and 0 <= c + dc < cols and board[r + dr][c + dc] == 1 for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        if not adj_black:
            board[r][c] = 1
            if all(visible_white_count(board, cr, cc) >= val for cr, cc, val in clue_cells):
                backtrack(idx + 1)
            board[r][c] = 0

    backtrack(0)
    return solutions
