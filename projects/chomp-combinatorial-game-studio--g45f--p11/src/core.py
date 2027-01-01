"""Exact memoized Chomp combinatorial game solver (state = non-increasing row lengths tuple)."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional, Tuple

State = Tuple[int, ...]


def make_board(rows: int, cols: int) -> State:
    if rows < 1 or cols < 1:
        raise ValueError("rows and cols must be >= 1")
    return tuple([cols] * rows)


def apply_bite(state: State, r: int, c: int) -> State:
    """Eat square (r, c) and everything with row >= r and col >= c (poison is (0, 0))."""
    if r < 0 or r >= len(state) or c < 0 or c >= state[r]:
        raise ValueError("Invalid bite coordinate")
    new_rows = []
    for i, length in enumerate(state):
        if i < r:
            new_rows.append(length)
        else:
            nl = min(length, c)
            if nl > 0:
                new_rows.append(nl)
    return tuple(new_rows)


@lru_cache(maxsize=None)
def is_winning(state: State) -> bool:
    """Return True iff the player to move has a forced win (poison is (0, 0))."""
    if state == (1,):
        return False  # Only poison square left -> current player loses
    for r, length in enumerate(state):
        for c in range(length):
            if r == 0 and c == 0:
                continue
            nxt = apply_bite(state, r, c)
            if not is_winning(nxt):
                return True
    return False


def best_move(state: State) -> Optional[Tuple[int, int]]:
    """Return a winning bite (r, c) if one exists, else None."""
    for r, length in enumerate(state):
        for c in range(length):
            if r == 0 and c == 0:
                continue
            if not is_winning(apply_bite(state, r, c)):
                return (r, c)
    return None
