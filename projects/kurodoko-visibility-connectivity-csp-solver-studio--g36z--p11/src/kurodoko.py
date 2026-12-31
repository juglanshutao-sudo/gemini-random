from collections import deque
from typing import Dict, List, Optional, Tuple

def validate_grid(clues: List[List[Optional[int]]]) -> Tuple[int, int]:
    if not clues or not clues[0]:
        raise ValueError("Grid must be non-empty")
    cols = len(clues[0])
    if any(len(row) != cols for row in clues):
        raise ValueError("Grid must be rectangular")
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
        return True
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
    for r in range(rows):
        for c in range(cols):
            if clues[r][c] is not None:
                if board[r][c] != 0:
                    return False
                if visible_white_count(board, r, c) != clues[r][c]:
                    return False
            if board[r][c] == 1:
                for dr, dc in ((1, 0), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if nr < rows and nc < cols and board[nr][nc] == 1:
                        return False
    return is_white_connected(board)

def solve_kurodoko(clues: List[List[Optional[int]]], max_solutions: int = 2) -> List[List[List[int]]]:
    rows, cols = validate_grid(clues)
    board = [[0] * cols for _ in range(rows)]
    clue_cells = [(r, c, clues[r][c]) for r in range(rows) for c in range(cols) if clues[r][c] is not None]
    free_cells = [(r, c) for r in range(rows) for c in range(cols) if clues[r][c] is None]
    solutions: List[List[List[int]]] = []

    def min_possible_vis(r: int, c: int) -> int:
        return visible_white_count(board, r, c)

    def backtrack(idx: int):
        if len(solutions) >= max_solutions:
            return
        if idx == len(free_cells):
            if verify_solution(clues, board):
                solutions.append([row[:] for row in board])
            return
        r, c = free_cells[idx]
        # Try white (0)
        board[r][c] = 0
        backtrack(idx + 1)
        # Try black (1) if no adjacent black
        adj_black = any(0 <= r + dr < rows and 0 <= c + dc < cols and board[r + dr][c + dc] == 1 for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        if not adj_black:
            board[r][c] = 1
            # Prune if any clue now sees strictly fewer than required (making more cells black only reduces visibility)
            ok = all(min_possible_vis(cr, cc) >= val for cr, cc, val in clue_cells)
            if ok:
                backtrack(idx + 1)
            board[r][c] = 0

    backtrack(0)
    return solutions
