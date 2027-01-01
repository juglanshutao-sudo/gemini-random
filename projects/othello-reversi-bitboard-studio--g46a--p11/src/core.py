"""64-Bit Bitboard Othello / Reversi Engine with Mobility + Corner Alpha-Beta AI."""

from __future__ import annotations

from typing import List, Optional, Tuple

FULL = (1 << 64) - 1
NOT_A_FILE = 0xFEFEFEFEFEFEFEFE
NOT_H_FILE = 0x7F7F7F7F7F7F7F7F
CORNERS = 0x8100000000000081

DIRS = [
    (1, NOT_A_FILE),
    (-1, NOT_H_FILE),
    (8, FULL),
    (-8, FULL),
    (9, NOT_A_FILE),
    (7, NOT_H_FILE),
    (-7, NOT_A_FILE),
    (-9, NOT_H_FILE),
]


def _validate_boards(me: int, opp: int) -> None:
    if not (0 <= me <= FULL and 0 <= opp <= FULL):
        raise ValueError("Bitboards must fit within 64-bit unsigned range")
    if (me & opp) != 0:
        raise ValueError("Player and opponent bitboards must not overlap")


def initial_boards() -> Tuple[int, int]:
    """Return (black, white) standard Othello starting bitboards."""
    black = (1 << (3 * 8 + 4)) | (1 << (4 * 8 + 3))
    white = (1 << (3 * 8 + 3)) | (1 << (4 * 8 + 4))
    return black, white


def _shift(bb: int, d: int, mask: int) -> int:
    if d > 0:
        return ((bb << d) & FULL) & mask
    return (bb >> (-d)) & mask


def legal_moves_mask(me: int, opp: int) -> int:
    _validate_boards(me, opp)
    empty = FULL ^ (me | opp)
    moves = 0
    for d, mask in DIRS:
        t = _shift(me, d, mask) & opp
        for _ in range(5):
            t |= _shift(t, d, mask) & opp
        moves |= _shift(t, d, mask) & empty
    return moves


def apply_move(me: int, opp: int, sq: int) -> Tuple[int, int]:
    _validate_boards(me, opp)
    if not (0 <= sq < 64):
        raise ValueError("Square index must be in 0..63")
    bit = 1 << sq
    if (bit & legal_moves_mask(me, opp)) == 0:
        raise ValueError(f"Illegal move at square {sq}")
    flips = 0
    for d, mask in DIRS:
        line = 0
        cur = _shift(bit, d, mask)
        while cur & opp:
            line |= cur
            cur = _shift(cur, d, mask)
        if cur & me:
            flips |= line
    return me | bit | flips, opp ^ flips


def evaluate(me: int, opp: int) -> int:
    my_c = (me & CORNERS).bit_count()
    op_c = (opp & CORNERS).bit_count()
    my_m = legal_moves_mask(me, opp).bit_count()
    op_m = legal_moves_mask(opp, me).bit_count()
    return 25 * (my_c - op_c) + 3 * (my_m - op_m) + (me.bit_count() - opp.bit_count())


def alphabeta(me: int, opp: int, depth: int, alpha: int, beta: int) -> int:
    moves = legal_moves_mask(me, opp)
    if depth == 0:
        return evaluate(me, opp)
    if moves == 0:
        opp_moves = legal_moves_mask(opp, me)
        if opp_moves == 0:
            diff = me.bit_count() - opp.bit_count()
            if diff > 0:
                return 10000 + diff
            if diff < 0:
                return -10000 + diff
            return 0
        return -alphabeta(opp, me, depth - 1, -beta, -alpha)
    best = -10**9
    m = moves
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        n_me, n_opp = apply_move(me, opp, sq)
        val = -alphabeta(n_opp, n_me, depth - 1, -beta, -alpha)
        if val > best:
            best = val
        if val > alpha:
            alpha = val
        if alpha >= beta:
            break
    return best


def best_move(me: int, opp: int, depth: int = 3) -> Optional[int]:
    moves = legal_moves_mask(me, opp)
    if moves == 0:
        return None
    best_sq = None
    alpha = -10**9
    beta = 10**9
    m = moves
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        n_me, n_opp = apply_move(me, opp, sq)
        val = -alphabeta(n_opp, n_me, depth - 1, -beta, -alpha)
        if val > alpha:
            alpha = val
            best_sq = sq
    return best_sq


def mask_to_coords(mask: int) -> List[Tuple[int, int]]:
    out = []
    m = mask
    while m:
        lsb = m & -m
        sq = lsb.bit_length() - 1
        m ^= lsb
        out.append((sq // 8, sq % 8))
    return out
