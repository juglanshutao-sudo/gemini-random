"""Exact memoized Chomp combinatorial game solver (state = non-increasing row lengths tuple)."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional, Tuple

State = Tuple[int, ...]


def _check_int(name: str, val: int) -> None:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{name} must be an integer, not {type(val).__name__}")


def make_board(rows: int, cols: int) -> State:
    _check_int("rows", rows)
    _check_int("cols", cols)
    if rows < 1 or cols < 1:
        raise ValueError("rows and cols must be >= 1")
    return tuple([cols] * rows)


def apply_bite(state: State, r: int, c: int) -> State:
    """Eat square (r, c) and everything with row >= r and col >= c (poison is (0, 0))."""
    _check_int("r", r)
    _check_int("c", c)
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
    if not state or state == (1,):
        return False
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
